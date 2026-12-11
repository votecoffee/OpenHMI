"""Synthetic source/destination libraries for the frozen control-package drill."""
from io import BytesIO
from pathlib import Path

PASSWORD = 'NativeControlPackageOnly-2026!'


def prepare_fixture(work):
    # Imported only by source-side fixture preparation, never the native controller.
    from PIL import Image
    from openhmi.canvas import CanvasImages
    from openhmi.project_models import Project, default_project
    from openhmi.projects import ProjectStore
    from openhmi.security import Security
    from openhmi.security_routes import SecurityChange

    def seed(name, project, source=False, reject=False):
        path=work/name/'Fixture.openhmi.sqlite3'
        path.parent.mkdir();(path.parent/'logs').mkdir()
        store=ProjectStore(path,initial_project=Project.model_validate(project))
        try:
            images=CanvasImages(store)
            if source:
                assert images.put(raw.getvalue(),'private-source-image-name.png')==image_id
            security=Security(store)
            security.change(SecurityChange(operation='user',expected_version=security.snapshot()['version'],
                name='admin',groups=['Administrators'],password=PASSWORD,reason='Synthetic native package fixture'),'test-console')
            if source:
                security.change(SecurityChange(operation='group',expected_version=security.snapshot()['version'],
                    name='SourceMaintenance',permissions=['runtime.operate'],reason='Synthetic source-only group'),'test-console')
            if reject:
                with store.transaction() as db:
                    db.execute("CREATE TRIGGER reject_fragment BEFORE UPDATE ON project BEGIN SELECT RAISE(ABORT,'Synthetic native staging failure'); END")
        finally:
            store.close()
        return str(path)

    raw=BytesIO();Image.new('RGB',(24,20),'#888888').save(raw,format='PNG')
    temporary=ProjectStore()
    try:
        image_id=CanvasImages(temporary).put(raw.getvalue())
    finally:
        temporary.close()
    source=default_project().model_dump()
    source['title']='Private source title'
    source['connections']=[dict(id='source_status',name='Source only',path='OFFLINE_SOURCE_NOT_A_DEVICE/0',enabled=False)]
    source['tags']=[dict(name='SourceValve',type='struct',writable=True,udt_type='Valve',address='PRIVATE_SOURCE_TAG_ADDRESS',
        initial={'Status':{'Ready':False},'Level':0.0,'PrivateUnused':'Do not export this value'},
        members={'Status.Ready':'boolean','Level':'number','PrivateUnused':'string'})]
    source['faceplates']=[dict(id='ValveCard',name='Valve',udt_type='Valve',members={'Status.Ready':'boolean','Level':'number'},controls=[
        dict(id='level',kind='numeric',label='Level',tag='$.Level'),
        dict(id='ready',kind='button',label='Toggle ready',mode='toggle',target='$.Status.Ready',security_groups=['SourceMaintenance']),
        dict(id='picture',kind='image',label='Picture',image=image_id)])]
    controls=[dict(id='valve',kind='faceplate',label='Valve',root_tag='SourceValve',template='ValveCard'),
              dict(id='number',kind='numeric',label='Level copy',tag='SourceValve.Level'),
              dict(id='link',kind='connection_status',label='Status',connection='source_status'),
              dict(id='recipes',kind='recipe',label='Destination recipes')]
    boxes={item['id']:dict(x=100+i*200,y=120,width=180,height=100,z=i+1,group='assembly') for i,item in enumerate(controls)}
    source['screens']=[dict(id='assembly_view',title='Source view',controls=controls,layout=dict(width=1024,height=640,boxes=boxes,
        containers={'stack':dict(x=300,y=100,width=400,height=160,mode='stack',members=['number','link'],group='assembly')},
        decorations={'background':dict(kind='image',label='Machine background',image=image_id,locked=True,
                                     x=80,y=80,width=900,height=400,z=0)}))]
    source['languages'].append(dict(code='zh',name='中文',flag='cn',translations={
        'control.assembly_view__valve.label':'阀门','control.assembly_view__valve__level.label':'液位',
        'control.unrelated.label':'Do not export unrelated translation'}))
    destination=default_project().model_dump()
    destination['tags']=[dict(name='TargetValve',type='struct',writable=True,udt_type='Valve',
        initial={'Status':{'Ready':False},'Level':0.0},members={'Status.Ready':'boolean','Level':'number'})]
    destination['connections']=[dict(id='target_status',name='Destination only',path='OFFLINE_DEST_NOT_A_DEVICE/0',enabled=False)]
    destination['screens']=[dict(id='destination',title='Target',controls=[],layout=dict(width=1200,height=800,boxes={}))]
    return dict(source=seed('source',source,source=True),destination=seed('destination',destination),
                reject=seed('reject',destination,reject=True),image_id=image_id)
