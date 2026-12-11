"""Portable data through real SQL/HTTP; imports never Apply or acquire tags."""
from copy import deepcopy
from io import BytesIO
import json
import sqlite3
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image

from openhmi.server import create_app
from openhmi.control_package_models import PackageExport,PackageImport,PackagePreview
from openhmi.security_routes import SecurityChange
from tests.test_frontend_contract import frontend
from tests.test_security import bootstrap,PASSWORD


class ControlPackageTests(unittest.TestCase):
    def app(self):
        app=create_app()
        self.addCleanup(app.state.store.close)
        self.addCleanup(app.state.driver.close)
        app.state.driver.factory=lambda *_:self.fail('Portable import must not connect')
        client=TestClient(app)
        self.addCleanup(client.close)
        return app,client

    def save(self,client,project):
        before=client.get('/api/project').json()
        reply=client.put('/api/project/draft',json=dict(expected_revision=before['draft_revision'],project=project))
        self.assertEqual(reply.status_code,200,reply.text)

    def export(self,client,ids,screen='overview'):
        state=client.get('/api/project').json()
        body=dict(project_instance=state['project_instance'],expected_revision=state['draft_revision'],screen=screen,selected_ids=ids)
        response=client.post('/api/control-packages/export',json=body)
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.headers['cache-control'],'no-store')
        return response.json()

    def request(self,client,package,**changes):
        state=client.get('/api/project').json()
        return dict(project_instance=state['project_instance'],expected_revision=state['draft_revision'],
                    package=package,**changes)

    def rich_source(self):
        app,client=self.app()
        bootstrap(app)
        client.post('/api/security/login',json={'name':'admin','password':PASSWORD}).raise_for_status()
        security=app.state.security
        security.change(SecurityChange(operation='group',expected_version=security.snapshot()['version'],
            name='SourceMaintenance',permissions=['runtime.operate'],reason='Synthetic package source'),'fixture')
        raw=BytesIO();Image.new('RGB',(12,10),'#888888').save(raw,format='PNG')
        image=client.post('/api/canvas-images',content=raw.getvalue(),params={'name':'private-source-image.png'}).json()['id']
        project=client.get('/api/project').json()['draft']
        project['tags']=[dict(name='SourceValve',type='struct',udt_type='Valve',writable=True,
            initial={'Status':{'Ready':False},'Level':0.0,'PrivateUnused':'DoNotExportValue'},
            members={'Status.Ready':'boolean','Level':'number','PrivateUnused':'string'})]
        project['faceplates']=[dict(id='ValveCard',name='Valve',udt_type='Valve',members={'Status.Ready':'boolean','Level':'number'},controls=[
            dict(id='level',kind='numeric',label='Level',tag='$.Level'),
            dict(id='ready',kind='button',label='Toggle ready',mode='toggle',target='$.Status.Ready',security_groups=['SourceMaintenance']),
            dict(id='photo',kind='image',label='Photo',image=image)])]
        controls=[dict(id='valve',kind='faceplate',label='Valve',template='ValveCard',root_tag='SourceValve'),
                  dict(id='number',kind='numeric',label='Level copy',tag='SourceValve.Level')]
        layout=dict(width=800,height=600,boxes={
            'valve':dict(x=100,y=120,width=240,height=160,z=2,group='assembly'),
            'number':dict(x=400,y=120,width=160,height=80,z=3,group='assembly')},
            containers={'stack':dict(x=400,y=100,width=180,height=160,mode='stack',members=['number'],group='assembly')},
            decorations={'plate':dict(kind='image',label='Machine',image=image,x=80,y=80,width=540,height=240,z=0,group='assembly')})
        project['screens']=[dict(id='details',title='Details',controls=controls,layout=layout)]
        project['languages'].append(dict(code='zh',name='中文',flag='cn',translations={
            'control.details__valve.label':'阀门','control.details__valve__level.label':'液位',
            'control.details__number.label':'测量','control.unrelated.label':'Private unused label'}))
        self.save(client,project)
        return app,client,image

    def test_grid_export_import_new_ids_and_live_state_unchanged(self):
        source,src=self.app();target,dst=self.app()
        package=self.export(src,['level'])
        self.assertEqual(set(package),{'format','version','controls','layout','faceplates','languages','tags','security_groups','connections','images'})
        self.assertNotIn('project_id',json.dumps(package))
        before=dst.get('/api/project').json();driver=deepcopy(target.state.driver.project)
        body=self.request(dst,package)
        preview=dst.post('/api/control-packages/preview',json=body)
        self.assertEqual(preview.status_code,200,preview.text)
        self.assertTrue(preview.json()['ready'])
        PackagePreview.model_validate(preview.json())
        self.assertEqual(dst.get('/api/project').json(),before)
        with patch.object(target.state.driver,'configure',side_effect=AssertionError('No Apply')):
            imported=dst.post('/api/control-packages/import',json=body)
        self.assertEqual(imported.status_code,200,imported.text)
        after=dst.get('/api/project').json()
        self.assertEqual(after['active'],before['active'])
        self.assertEqual(after['active_revision'],before['active_revision'])
        self.assertEqual(after['draft_revision'],before['draft_revision']+1)
        self.assertEqual(target.state.driver.project,driver)
        self.assertNotEqual(after['draft']['controls'][-1]['id'],'level')
        again=dst.post('/api/control-packages/import',json=self.request(dst,package))
        self.assertEqual(again.status_code,200,again.text)
        ids=[item['id'] for item in again.json()['draft']['controls']]
        self.assertEqual(len(ids),len(set(ids)))

    def test_secondary_canvas_group_udt_images_languages_and_explicit_mappings(self):
        source,src,image=self.rich_source();target,dst=self.app()
        package=self.export(src,['valve'],'details')
        self.assertEqual(len(package['controls']),2)  # group/container closure
        self.assertEqual(set(package['images']),{image})
        self.assertNotIn('private-source-image',json.dumps(package))
        self.assertNotIn('Private unused',json.dumps(package))
        self.assertNotIn('PrivateUnused',json.dumps(package))
        self.assertNotIn('DoNotExportValue',json.dumps(package))
        self.assertNotIn('details__',json.dumps(package))
        self.assertEqual(package['layout']['boxes']['valve']['x'],20)
        project=dst.get('/api/project').json()['draft']
        project['tags']=[dict(name='TargetValve',type='struct',udt_type='Valve',writable=True,
            initial={'Status':{'Ready':False},'Level':0.0},members={'Status.Ready':'boolean','Level':'number'})]
        project['screens']=[dict(id='destination',title='Target',controls=[],layout=dict(width=1000,height=700,boxes={}))]
        self.save(dst,project)
        before=dst.get('/api/project').json()
        unmapped=self.request(dst,package,screen='destination')
        preview=dst.post('/api/control-packages/preview',json=unmapped)
        self.assertEqual(preview.status_code,200,preview.text)
        self.assertFalse(preview.json()['ready'])
        self.assertEqual(dst.post('/api/control-packages/import',json=unmapped).status_code,422)
        self.assertEqual(dst.get('/api/project').json(),before)
        body=self.request(dst,package,screen='destination',tags={'SourceValve':'TargetValve'},
                          security_groups={'SourceMaintenance':'Operators'},x=40,y=30)
        conflict=deepcopy(body);conflict['tags']['SourceValve.Level']='TankLevel'
        self.assertEqual(dst.post('/api/control-packages/preview',json=conflict).status_code,422)
        self.assertEqual(dst.get('/api/project').json(),before)
        preview=dst.post('/api/control-packages/preview',json=body)
        self.assertEqual(preview.status_code,200,preview.text)
        self.assertTrue(preview.json()['ready'])
        result=dst.post('/api/control-packages/import',json=body)
        self.assertEqual(result.status_code,200,result.text)
        draft=result.json()['draft'];screen=draft['screens'][0]
        valve=next(item for item in screen['controls'] if item['kind']=='faceplate')
        self.assertEqual(valve['root_tag'],'TargetValve')
        self.assertNotEqual(valve['template'],'ValveCard')
        template=next(item for item in draft['faceplates'] if item['id']==valve['template'])
        self.assertEqual(template['controls'][0]['tag'],'$.Level')
        self.assertEqual(template['controls'][1]['security_groups'],['Operators'])
        numeric=next(item for item in screen['controls'] if item['kind']=='numeric')
        self.assertEqual(numeric['tag'],'TargetValve.Level')
        self.assertEqual(screen['layout']['boxes'][valve['id']]['x'],60)
        container,=screen['layout']['containers'].values()
        self.assertEqual(container['members'],[numeric['id']])
        self.assertNotEqual(container['group'],'assembly')
        translations=next(item for item in draft['languages'] if item['code']=='zh')['translations']
        self.assertEqual(translations['control.destination__'+valve['id']+'__level.label'],'液位')
        self.assertEqual(dst.get('/api/canvas-images/'+image).content,src.get('/api/canvas-images/'+image).content)
        self.assertEqual(dst.get('/api/project').json()['active'],before['active'])

    def test_bad_inputs_and_stale_identity_or_revision_never_change_draft(self):
        source,src=self.app();target,dst=self.app();package=self.export(src,['level'])
        before=dst.get('/api/project').json()
        for mutate in (lambda p:p.update(version=2),lambda p:p.update(version=True),
                       lambda p:p.pop('format'),lambda p:p.update(users=[{'name':'secret'}]),
                       lambda p:p['controls'][0].update(kind='unknown'),lambda p:p.update(images={'bad':'bad'}),
                       lambda p:p.update(tags={})):
            bad=deepcopy(package);mutate(bad)
            result=dst.post('/api/control-packages/import',json=self.request(dst,bad))
            self.assertEqual(result.status_code,422,result.text)
            self.assertEqual(dst.get('/api/project').json(),before)
        for field,value in [('expected_revision',before['draft_revision']+1),('project_instance','0'*32)]:
            body=self.request(dst,package);body[field]=value
            result=dst.post('/api/control-packages/import',json=body)
            self.assertEqual(result.status_code,409,result.text)
            self.assertEqual(dst.get('/api/project').json(),before)
        with patch('openhmi.control_package_routes.MAX_REQUEST',100):
            self.assertEqual(dst.post('/api/control-packages/import',content=b' '*101).status_code,413)

    def test_asset_insert_and_draft_roll_back_together_on_sql_failure(self):
        source,src,image=self.rich_source();target,dst=self.app()
        package=self.export(src,['valve'],'details')
        project=dst.get('/api/project').json()['draft']
        project['tags']=src.get('/api/project').json()['draft']['tags']
        project['screens']=[dict(id='destination',title='Target',controls=[],layout=dict(width=1000,height=700,boxes={}))]
        self.save(dst,project)
        before=dst.get('/api/project').json()
        body=self.request(dst,package,screen='destination',security_groups={'SourceMaintenance':'Operators'})
        with patch('openhmi.control_package_service.MAX_PROJECT_IMAGES',1):
            self.assertEqual(dst.post('/api/control-packages/preview',json=body).status_code,422)
            self.assertEqual(dst.post('/api/control-packages/import',json=body).status_code,422)
        corrupted=deepcopy(body);corrupted['package']['images'][image]='Y29ycnVwdA=='
        self.assertEqual(dst.post('/api/control-packages/import',json=corrupted).status_code,422)
        self.assertEqual(dst.get('/api/project').json(),before)
        with target.state.store.transaction() as db:
            db.execute("CREATE TRIGGER reject_fragment BEFORE UPDATE ON project BEGIN SELECT RAISE(ABORT,'Synthetic staging failure'); END")
        result=dst.post('/api/control-packages/import',json=body)
        self.assertEqual(result.status_code,503,result.text)
        self.assertEqual(dst.get('/api/project').json(),before)
        self.assertEqual(dst.get('/api/canvas-images/'+image).status_code,404)

    def test_locked_background_decoration_remains_locked_with_new_identity(self):
        source,src=self.app();target,dst=self.app()
        for client in (src,dst):
            project=client.get('/api/project').json()['draft']
            project['layout']=dict(width=1024,height=640,boxes={item['id']:dict(x=(i%4)*240,y=(i//4)*100,width=220,height=80)
                for i,item in enumerate(project['controls'])})
            if client is src:
                project['layout']['decorations']={'plate':dict(kind='rectangle',label='Machine plate',locked=True,
                    x=10,y=200,width=300,height=120)}
            self.save(client,project)
        package=self.export(src,['plate'])
        self.assertEqual(package['controls'],[])
        result=dst.post('/api/control-packages/import',json=self.request(dst,package,x=15,y=20))
        self.assertEqual(result.status_code,200,result.text)
        decorations=result.json()['draft']['layout']['decorations']
        self.assertNotIn('plate',decorations)
        item,=decorations.values()
        self.assertTrue(item['locked'])
        self.assertEqual((item['x'],item['y']),(15,20))

    def test_permissions_and_real_frontend_serializers(self):
        app,client=self.app();package=self.export(client,['level']);snapshot=client.get('/api/project').json()
        contract=frontend('control_packages',snapshot=snapshot,package=package)
        PackageExport.model_validate(contract['export'])
        PackageImport.model_validate(contract['import'])
        preview=client.post('/api/control-packages/preview',json=contract['import'])
        self.assertEqual(preview.status_code,200,preview.text)
        data=preview.json()
        cases=[data,{**data,'ready':False},{**data,'image_count':9},{**data,'control_count':'1'},
               {**data,'project_instance':'0'*32},{**data,'draft_revision':data['draft_revision']+1}]
        self.assertEqual(frontend('control_packages',snapshot=snapshot,package=package,previews=cases)['previews'],[True,False,False,False,False,False])
        bootstrap(app)
        for endpoint,body in [('export',contract['export']),('preview',contract['import']),('import',contract['import'])]:
            self.assertEqual(client.post('/api/control-packages/'+endpoint,json=body).status_code,401)

    def test_recipe_view_and_connection_status_use_destination_resources_only(self):
        source,src=self.app();target,dst=self.app()
        project=src.get('/api/project').json()['draft']
        project['connections']=[dict(id='source_plc',name='Source only',path='source-private-path/0',enabled=False)]
        project['controls'].extend([dict(id='summary',kind='connection_status',label='Connection',connection='source_plc'),
                                   dict(id='recipes',kind='recipe',label='Destination recipes')])
        self.save(src,project)
        package=self.export(src,['summary','recipes'])
        self.assertNotIn('source-private-path',json.dumps(package))
        project=dst.get('/api/project').json()['draft']
        project['connections']=[dict(id='target_plc',name='Destination only',path='destination-private-path/0',enabled=False)]
        self.save(dst,project)
        before=dst.get('/api/project').json()
        body=self.request(dst,package)
        preview=dst.post('/api/control-packages/preview',json=body)
        self.assertFalse(preview.json()['ready'])
        self.assertEqual(preview.json()['unresolved'][0]['kind'],'connection')
        body['connections']={'source_plc':'target_plc'}
        result=dst.post('/api/control-packages/import',json=body)
        self.assertEqual(result.status_code,200,result.text)
        imported=result.json()['draft']['controls'][-2:]
        self.assertEqual(imported[0]['connection'],'target_plc')
        self.assertEqual(imported[1]['kind'],'recipe')
        self.assertEqual(result.json()['draft']['connections'],before['draft']['connections'])
        self.assertEqual(dst.get('/api/project').json()['active'],before['active'])

    def test_export_revalidates_dependency_limits_after_collecting_images(self):
        app,client=self.app()
        project=client.get('/api/project').json()['draft']
        selected=[]
        for index in range(9):
            raw=BytesIO();Image.new('RGB',(20+index,10),'#888888').save(raw,format='PNG')
            image=client.post('/api/canvas-images',content=raw.getvalue()).json()['id']
            identifier='picture_'+str(index);selected.append(identifier)
            project['controls'].append(dict(id=identifier,kind='image',label='Picture',image=image))
        self.save(client,project)
        before=client.get('/api/project').json()
        result=client.post('/api/control-packages/export',json=dict(project_instance=before['project_instance'],
            expected_revision=before['draft_revision'],selected_ids=selected))
        self.assertEqual(result.status_code,422,result.text)
        self.assertEqual(client.get('/api/project').json(),before)
