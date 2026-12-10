"""Create the public local-only showcase; never uses a PLC or customer project."""
import argparse
from pathlib import Path

from openhmi.projects import Project, ProjectStore
from openhmi.workspace import ProjectWorkspace


def showcase():
    controls = [
        dict(kind='label', id='intro', label='LOCAL SHOWCASE  /  No PLC connection', font_size=18, weight='bold'),
        dict(kind='tank', id='tank', label='Blend tank level', tag='ShowcaseLevel', unit='%', decimals=1,
             minimum=0, maximum=100, normal_low=20, normal_high=80),
        dict(kind='gauge', id='flow', label='Transfer flow', tag='ShowcaseFlow', unit='L/min', decimals=1,
             minimum=0, maximum=60, normal_low=15, normal_high=45),
        dict(kind='numeric', id='temperature', label='Product temperature', tag='ShowcaseTemperature', unit='°C', decimals=1),
        dict(kind='indicator', id='motor', label='Agitator running', tag='ShowcaseRunning'),
        dict(kind='trend', id='trend', label='Live process history', tags=['ShowcaseLevel','ShowcaseFlow'], seconds=60,
             series={'ShowcaseLevel':dict(decimals=1,minimum=0,maximum=100), 'ShowcaseFlow':dict(decimals=1,minimum=0,maximum=60)}),
        dict(kind='input', id='level_entry', label='Set tank level', tag='ShowcaseLevel', unit='%', decimals=1, minimum=0,maximum=100),
        dict(kind='toggle_switch', id='fault', label='Test process alarm', tag='ShowcaseFault'),
        dict(kind='alarm', id='alarm', label='Process alarm status', tag='ShowcaseFault', priority=2),
    ]
    positions = [(24,16,1260,40),(24,72,250,260),(294,72,250,260),(24,352,250,100),
                 (294,352,250,100),(568,72,716,380),(24,476,430,180),(478,476,300,180),(802,476,482,180)]
    return Project.model_validate(dict(title='OpenHMI · Mixing cell',columns=3,update_ms=250,
        connections=[], tags=[dict(name=name,type=kind,initial=value,writable=True) for name,kind,value in [
            ('ShowcaseLevel','number',42.0),('ShowcaseFlow','number',35.2),('ShowcaseTemperature','number',68.5),
            ('ShowcaseRunning','boolean',True),('ShowcaseFault','boolean',False)]],
        controls=controls,layout=dict(width=1312,height=680,grid=8,snap=True,
            boxes={control['id']:dict(x=x,y=y,width=w,height=h,z=i) for i,(control,(x,y,w,h)) in enumerate(zip(controls,positions))}),
        historian=dict(tags=[dict(tag=tag,sample_ms=250) for tag in ['ShowcaseLevel','ShowcaseFlow']]),
        alarms=[dict(id='showcase_fault',tag='ShowcaseFault',message='Blend cell needs attention',priority=2,
            cause='The local showcase alarm switch is enabled.',
            response='1. Inspect the highlighted process condition.\n2. Clear Test process alarm after correcting the cause.\n3. Acknowledge the alarm and verify normal operation.')]))


def build(output):
    output.mkdir(parents=True,exist_ok=False)
    database=output/'Showcase.openhmi.sqlite3'
    ProjectStore(database,initial_project=showcase()).close()
    workspace=ProjectWorkspace(database)
    try: (output/'OpenHMI-Showcase-backup.zip').write_bytes(workspace.export())
    finally: workspace.current.state.store.close()
    return database


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path,help='New local showcase folder')
    print(build(parser.parse_args().output))
