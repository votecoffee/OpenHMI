"""Bounded frozen portable-fragment round trips in owned, PLC-held libraries."""
import argparse
import base64
from copy import deepcopy
import hashlib
import http.cookiejar
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request

from control_package_fixture import PASSWORD
from runtime_drill_http import wait_until
from windows_console_drill import api,check,run_controller


def worker(config_path):
    config=json.loads(config_path.read_text(encoding='utf-8'))
    work=config_path.parent
    kernel=api()
    report=dict(enabled_plc_connections=0,soak=False,path_has_python_or_node=False)
    process=None
    log=None
    try:
        wait_until(lambda:(work/'job-assigned').exists(),15,'Owned job assignment')
        temporary=work/'runtime-temp';temporary.mkdir()
        os.environ['TEMP']=os.environ['TMP']=str(temporary)

        def stop():
            nonlocal process,log
            if process is not None:
                if process.poll() is None:
                    check(kernel.GenerateConsoleCtrlEvent(0,0))
                assert process.wait(timeout=30)==0
                process=None
                log.close();log=None

        def launch(name,path):
            nonlocal process,log
            with socket.socket() as reservation:
                reservation.bind(('127.0.0.1',0));port=reservation.getsockname()[1]
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),
                        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            def request(route,data=None,binary=False):
                body=json.dumps(data).encode('utf-8') if data is not None else None
                query=urllib.request.Request(f'http://127.0.0.1:{port}'+route,body,{'Content-Type':'application/json'})
                try:
                    response=opener.open(query,timeout=5)
                except urllib.error.HTTPError as error:
                    response=error
                with response:
                    raw=response.read()
                    value=raw if binary and response.status==200 else json.loads(raw)
                    return response.status,value
            log=(work/(name+'.log')).open('wb')
            check(kernel.SetConsoleCtrlHandler(None,False))
            started=time.monotonic()
            process=subprocess.Popen([config['executable'],'--project',path,'--port',str(port),'--hold-connections'],
                                     stdout=log,stderr=log)
            check(kernel.SetConsoleCtrlHandler(None,True))
            def ready():
                if process.poll() is not None:
                    raise RuntimeError('Frozen runtime exited before readiness')
                try:
                    return request('/api/project')[0]==200
                except OSError:
                    return False
            wait_until(ready,60,'Frozen control-package readiness')
            report[name+'_http_ready_seconds']=round(time.monotonic()-started,3)
            assert request('/api/security/login',{'name':'admin','password':PASSWORD})[0]==200
            assert request('/api/python-worker')[0]==404
            state=request('/api/project')[1]
            assert not any(item['enabled'] for item in state['active']['connections'])
            assert request('/api/tags?status_only=true')[1]['plc_hold'] is True
            assert b'Portable control packages' in request('/static/vendor/app.js',binary=True)[1]
            assert request('/control-packages',binary=True)[0]==200
            return request,state

        source,state=launch('source',config['source'])
        exported=source('/api/control-packages/export',dict(project_instance=state['project_instance'],
            expected_revision=state['draft_revision'],screen='assembly_view',selected_ids=['valve','background']))
        assert exported[0]==200,exported
        fragment=exported[1]
        assert len(fragment['controls'])==4 and len(fragment['images'])==1
        text=json.dumps(fragment)
        for private in ('PrivateUnused','Do not export this value','PRIVATE_SOURCE_TAG_ADDRESS',
                        'Private source title','OFFLINE_SOURCE_NOT_A_DEVICE','private-source-image-name',
                        'Do not export unrelated translation',state['project_id']):
            assert private not in text,private
        assert source('/api/project')[1]==state
        (work/'exported-controls.json').write_text(json.dumps(fragment,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        stop()

        target,before=launch('destination',config['destination'])
        driver=target('/api/tags?status_only=true')[1]
        values=target('/api/tags')[1]['values']
        body=dict(project_instance=before['project_instance'],expected_revision=before['draft_revision'],package=fragment,
                  screen='destination',x=40,y=30)
        missing=target('/api/control-packages/preview',body)
        assert missing[0]==200 and missing[1]['ready'] is False,missing
        assert {'tag','security_group','connection'}<={item['kind'] for item in missing[1]['unresolved']}
        assert target('/api/control-packages/import',body)[0]==422
        body.update(tags={'SourceValve':'TargetValve'},security_groups={'SourceMaintenance':'Operators'},
                    connections={'source_status':'target_status'})
        preview=target('/api/control-packages/preview',body)
        assert preview[0]==200 and preview[1]['ready'] is True,preview
        assert target('/api/project')[1]==before
        assert target('/api/canvas-images')[1]['items']==[]
        for field,value in [('version',2),('format','unknown')]:
            bad=deepcopy(body);bad['package'][field]=value
            assert target('/api/control-packages/import',bad)[0]==422
        bad=deepcopy(body);bad['package']['images'][config['image_id']]=base64.b64encode(b'corrupt').decode()
        assert target('/api/control-packages/import',bad)[0]==422
        bad=deepcopy(body);bad['project_instance']='0'*32
        assert target('/api/control-packages/import',bad)[0]==409
        assert target('/api/project')[1]==before
        imported=target('/api/control-packages/import',body)
        assert imported[0]==200,imported
        after=target('/api/project')[1]
        assert after['draft_revision']==before['draft_revision']+1
        assert after['active']==before['active'] and after['active_revision']==before['active_revision']
        assert target('/api/tags?status_only=true')[1]==driver and target('/api/tags')[1]['values']==values
        draft=after['draft'];screen=draft['screens'][0]
        assert len(screen['controls'])==4
        assert {item['id'] for item in screen['controls']}.isdisjoint({'valve','number','link','recipes'})
        valve=next(item for item in screen['controls'] if item['kind']=='faceplate')
        number=next(item for item in screen['controls'] if item['kind']=='numeric')
        assert valve['root_tag']=='TargetValve' and number['tag']=='TargetValve.Level'
        assert valve['template']!='ValveCard'
        template=next(item for item in draft['faceplates'] if item['id']==valve['template'])
        assert template['controls'][0]['tag']=='$.Level' and template['controls'][1]['security_groups']==['Operators']
        assert next(item for item in screen['controls'] if item['kind']=='connection_status')['connection']=='target_status'
        assert draft['connections']==before['draft']['connections']
        container,=screen['layout']['containers'].values()
        assert number['id'] in container['members'] and container['group']!='assembly'
        decoration,=screen['layout']['decorations'].values()
        assert decoration['locked'] is True and decoration['image']==config['image_id']
        translations=next(item for item in draft['languages'] if item['code']=='zh')['translations']
        assert translations['control.destination__'+valve['id']+'__level.label']=='液位'
        image=target('/api/canvas-images/'+config['image_id'],binary=True)
        assert image[0]==200 and hashlib.sha256(image[1]).hexdigest()==config['image_id']
        assert target('/api/control-packages/import',body)[0]==409
        stop()

        target,restarted=launch('destination-restart',config['destination'])
        assert restarted['draft']==after['draft'] and restarted['active']==before['active']
        assert restarted['draft_revision']==after['draft_revision'] and restarted['active_revision']==before['active_revision']
        assert target('/api/tags?status_only=true')[1]==driver
        stop()

        rejected,before_reject=launch('rejection',config['reject'])
        denied={**body,'project_instance':before_reject['project_instance'],'expected_revision':before_reject['draft_revision']}
        assert rejected('/api/control-packages/preview',denied)[1]['ready'] is True
        failed=rejected('/api/control-packages/import',denied)
        assert failed[0]==503,failed
        assert rejected('/api/project')[1]==before_reject
        assert rejected('/api/canvas-images/'+config['image_id'])[0]==404
        assert rejected('/api/canvas-images')[1]['items']==[]
        stop()
        report.update(export_excludes_private_state=True,dependency_review=True,typed_udt_and_connection_mapping=True,
                      images_and_translations=True,locked_background=True,fresh_ids_and_membership=True,
                      rejected_imports_unchanged=True,atomic_sql_rollback=True,draft_survives_restart=True,
                      active_and_acquisition_state_unchanged=True,console_exits=[0,0,0,0])
    except BaseException as error:
        report['error']=f'{type(error).__name__}: {error}'
        raise
    finally:
        if process is not None and process.poll() is None:
            check(kernel.GenerateConsoleCtrlEvent(0,0));process.wait(timeout=30)
        if log is not None:
            log.close()
        (work/'worker-report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable',type=Path,required=True)
    parser.add_argument('--archive',type=Path,required=True)
    parser.add_argument('--work',type=Path,required=True,help='New owned PLC-free fixture folder')
    args=parser.parse_args()
    executable,archive,work=args.executable.resolve(),args.archive.resolve(),args.work.resolve()
    work.mkdir(parents=True,exist_ok=False)
    bundle=executable.parent if (executable.parent/'manifest.json').exists() else executable.parent/'OpenHMI'
    from package_candidate import verify_candidate
    identity=verify_candidate(bundle,archive,True)
    if executable.parent!=bundle:
        from PyInstaller.archive.readers import CArchiveReader
        from windows_standalone_spec import NOTICE_FILES
        reader=CArchiveReader(str(executable));entries={name.replace('\\','/'):name for name in reader.toc}
        for name in NOTICE_FILES:
            assert reader.extract(entries['notices/'+name])==(bundle/name).read_bytes()
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from control_package_fixture import prepare_fixture
    fixture=prepare_fixture(work)
    environment=dict(os.environ,PATH=str(Path(os.environ['SystemRoot'])/'System32'),TEMP=str(work),TMP=str(work))
    environment.pop('PYTHONHOME',None);environment.pop('PYTHONPATH',None)
    with socket.socket() as reservation:
        reservation.bind(('127.0.0.1',0));port=reservation.getsockname()[1]
    startup=[]
    for mode in ('--self-check','--preflight'):
        checked=subprocess.run([str(executable),mode,'--project',fixture['destination'],'--port',str(port)],env=environment,capture_output=True,text=True,
            timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
        startup.append(dict(mode=mode,exit=checked.returncode,data=json.loads(checked.stdout)))
        assert checked.returncode==0,startup[-1]
    (work/'startup-checks.json').write_text(json.dumps(startup,indent=2)+'\n',encoding='utf-8')
    result=run_controller(Path(__file__),work,dict(executable=str(executable),**fixture),timeout=180)
    result['candidate']=identity
    result['executable_sha256']=hashlib.sha256(executable.read_bytes()).hexdigest()
    result['sqlite_integrity']={}
    for name in ('source','destination','reject'):
        with sqlite3.connect(fixture[name]) as db:
            status=db.execute('pragma integrity_check').fetchone()[0]
            assert status=='ok'
            result['sqlite_integrity'][name]=status
    (work/'report.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--worker':
        worker(Path(sys.argv[2]))
    else:
        main()
