"""Pure control selection/dependency/remapping; persistence belongs to the service."""
from copy import deepcopy
import uuid

from .binding_project import build_tag_index
from .project_models import Project
from .screens import expanded_controls, referenced_tags
from .control_package_models import ControlPackage

TAG_FIELDS = {'tag', 'target', 'root_tag', 'visible_tag', 'enabled_tag', 'color_tag', 'minimum_tag',
              'maximum_tag', 'min_length_tag', 'max_length_tag', 'address_tag', 'refresh_tag',
              'confirmed_tag', 'setpoint_tag', 'tolerance_tag', 'x_tag', 'y_tag', 'start_tag', 'stop_tag'}


def screen(project, identifier):
    if identifier == 'overview':
        return project
    found = next((item for item in project['screens'] if item['id'] == identifier), None)
    if found is None:
        raise ValueError('Screen not found')
    return found


def image_ids(controls, layout, faceplates):
    result = set()
    if layout:
        result.update(item['image'] for item in layout['decorations'].values() if item.get('image'))
        if layout.get('background'):
            result.add(layout['background'])
    for control in [*controls, *(c for template in faceplates for c in template['controls'])]:
        result.update(control[field] for field in ('image', 'on_image', 'off_image') if control.get(field))
        result.update(state['image'] for state in control.get('states', []) if state.get('image'))
    return result


def dependencies(controls, templates):
    fragment = dict(title='Fragment', columns=2, controls=controls, screens=[], faceplates=templates)
    expanded = expanded_controls(fragment)
    tags = {tag for control in expanded for tag in referenced_tags(control)}
    for control in expanded:
        tags.update(value for key,value in (control.get('recording') or {}).items() if key in ('start_tag','stop_tag') and value)
    tags.update(item['root_tag'] for item in controls if item['kind'] == 'faceplate')
    all_controls = [*controls, *(c for template in templates for c in template['controls'])]
    return (tags, {group for control in all_controls for group in control.get('security_groups', [])},
            {control['connection'] for control in all_controls if control['kind']=='connection_status' and control.get('connection')})


def translate_key(key, mapping):
    for old, new in sorted(mapping.items(), key=lambda pair: -len(pair[0])):
        prefix = 'control.' + old
        if key.startswith(prefix + '.') or key.startswith(prefix + '__'):
            return 'control.' + new + key[len(prefix):]
    return None


def export_fragment(project, identifier, selected):
    source = screen(project, identifier)
    controls = {item['id']: item for item in source['controls']}
    layout = deepcopy(source.get('layout'))
    objects = {**(layout['boxes'] if layout else {}), **(layout['containers'] if layout else {}),
               **(layout['decorations'] if layout else {})}
    chosen = set(selected)
    if chosen - (controls.keys() | objects.keys()):
        raise ValueError('Selection contains an unknown object')
    while True:
        groups = {objects[key].get('group') for key in chosen if key in objects} - {None, ''}
        expanded = chosen | {key for key, box in objects.items() if box.get('group') in groups}
        for key in list(expanded):
            if layout and key in layout['containers']:
                expanded.update(layout['containers'][key]['members'])
            if layout:
                expanded.update(name for name, box in layout['containers'].items() if key in box['members'])
        if expanded == chosen:
            break
        chosen = expanded
    selected_controls = [deepcopy(item) for item in source['controls'] if item['id'] in chosen]
    needed = {item['template'] for item in selected_controls if item['kind'] == 'faceplate'}
    templates = [deepcopy(item) for item in project['faceplates'] if item['id'] in needed]
    if needed != {item['id'] for item in templates}:
        raise ValueError('Missing faceplate definition')
    if layout:
        layout['background'] = ''  # Screen background is not part of a selection.
        for field in ('boxes', 'containers', 'decorations'):
            layout[field] = {key: box for key, box in layout[field].items() if key in chosen}
        left = min(objects[key]['x'] for key in chosen)
        top = min(objects[key]['y'] for key in chosen)
        right = max(objects[key]['x'] + objects[key]['width'] for key in chosen)
        bottom = max(objects[key]['y'] + objects[key]['height'] for key in chosen)
        layout.update(width=max(160, right-left), height=max(120, bottom-top))
        for field in ('boxes', 'containers', 'decorations'):
            for box in layout[field].values():
                box['x'] -= left
                box['y'] -= top
    tags, groups, connections = dependencies(selected_controls, templates)
    kinds, sources, _ = build_tag_index(Project.model_validate(project))
    requirements = {}
    for tag in sorted(tags):
        if tag not in kinds:
            raise ValueError('Selection references an unknown tag: ' + tag)
        root, member = sources.get(tag, (None, ''))
        contracts = [template for instance in selected_controls if instance['kind']=='faceplate' and instance['root_tag']==tag
                     for template in templates if template['id']==instance['template']]
        requirements[tag] = dict(type=kinds[tag],members={name:kind for template in contracts for name,kind in template['members'].items()},
                                 udt_type=next((template['udt_type'] for template in contracts if template['udt_type']),''))
    groups = sorted(groups)
    prefix_map = {(item['id'] if identifier == 'overview' else identifier+'__'+item['id']):item['id'] for item in selected_controls}
    if layout:
        prefix_map.update({(key if identifier == 'overview' else identifier+'__'+key): key
                           for key, box in layout['containers'].items() if box.get('panels')})
    languages = []
    for language in project['languages']:
        translations = {new:value for key,value in language['translations'].items()
                        if (new := translate_key(key, prefix_map)) is not None}
        if translations:
            languages.append({**language, 'translations':translations})
    return ControlPackage(format='openhmi.controls',version=1,controls=selected_controls, layout=layout, faceplates=templates,
                          languages=languages, tags=requirements, security_groups=groups,connections=sorted(connections))


def prepare_fragment(package, project, options, known_groups):
    candidate = deepcopy(project)
    destination = screen(candidate, options.screen)
    kinds, sources, _ = build_tag_index(Project.model_validate(candidate))
    requirements = package.tags
    if options.tags.keys() - requirements.keys() or options.security_groups.keys() - set(package.security_groups) or options.connections.keys()-set(package.connections):
        raise ValueError('Mapping contains an undeclared dependency')
    def mapped(tag):
        if tag.startswith('$.') or not tag:
            return tag
        for old, new in sorted(options.tags.items(), key=lambda pair:-len(pair[0])):
            if tag == old or tag.startswith(old+'.'):
                return new + tag[len(old):]
        return tag
    roots={item.root_tag for item in package.controls if item.kind=='faceplate'}
    for name in options.tags:
        parents=sorted((root for root in roots if name.startswith(root+'.')),key=len,reverse=True)
        if parents and name not in roots:
            root=parents[0]
            if mapped(name)!=mapped(root)+name[len(root):]:
                raise ValueError('Faceplate member mappings must follow their root tag mapping')
    problems = []
    for name, requirement in requirements.items():
        target = mapped(name)
        root, member = sources.get(target, (None,''))
        if kinds.get(target) != requirement.type or (requirement.members and (not root or member or
                any(root.members.get(key) != value for key,value in requirement.members.items()))) or (
                requirement.udt_type and (not root or root.udt_type != requirement.udt_type)):
            problems.append(dict(kind='tag', source=name, target=target, expected_type=requirement.type))
    for group in package.security_groups:
        target = options.security_groups.get(group, group)
        if target not in known_groups:
            problems.append(dict(kind='security_group', source=group, target=target))
    configured={item['id'] for item in candidate['connections']}
    for name in package.connections:
        target=options.connections.get(name,name)
        if target not in configured:
            problems.append(dict(kind='connection',source=name,target=target))
    if problems:
        return None, {}, problems
    def rewrite(value):
        if isinstance(value,list):
            return [rewrite(item) for item in value]
        if not isinstance(value,dict):
            return value
        result = {}
        for key,item in value.items():
            if key in TAG_FIELDS and isinstance(item,str):
                result[key] = mapped(item)
            elif key == 'security_groups':
                result[key] = [options.security_groups.get(group,group) for group in item]
            elif key == 'connection' and isinstance(item,str):
                result[key] = options.connections.get(item,item)
            elif key == 'tags' and isinstance(item,list):
                result[key] = [mapped(tag) for tag in item]
            elif key == 'series' and isinstance(item,dict):
                result[key] = {mapped(tag):rewrite(settings) for tag,settings in item.items()}
            else:
                result[key] = rewrite(item)
        return result
    controls = rewrite([item.model_dump() for item in package.controls])
    templates = rewrite([item.model_dump() for item in package.faceplates])
    new_id = lambda: 'pkg_' + uuid.uuid4().hex
    ids = {item['id']:new_id() for item in controls}
    template_ids = {item['id']:new_id() for item in templates}
    for item in templates:
        item['id'] = template_ids[item['id']]
    for item in controls:
        item['id'] = ids[item['id']]
        if item['kind'] == 'faceplate':
            if item['template'] not in template_ids:
                raise ValueError('Package references a missing faceplate')
            item['template'] = template_ids[item['template']]
    destination['controls'].extend(controls)
    candidate['faceplates'].extend(templates)
    if package.layout:
        if not destination.get('layout'):
            raise ValueError('Canvas fragments require a canvas destination screen')
        layout = destination['layout']
        incoming = package.layout.model_dump()
        for field in ('containers','decorations'):
            ids.update({key:new_id() for key in incoming[field]})
        groups = {box['group']:new_id() for field in ('boxes','containers','decorations')
                  for box in incoming[field].values() if box['group']}
        for field in ('boxes','containers','decorations'):
            for key,box in incoming[field].items():
                box.update(x=box['x']+options.x, y=box['y']+options.y, group=groups.get(box['group'],''))
                if field == 'containers':
                    box['members'] = [ids[member] for member in box['members']]
                    for panel in box.get('panels', []):
                        panel['members'] = [ids[member] for member in panel['members']]
                layout[field][ids[key]] = box
    elif destination.get('layout'):
        raise ValueError('Grid fragments require a grid destination screen')
    language_map = {item['code']:item for item in candidate['languages']}
    prefix_map = {old:(new if options.screen == 'overview' else options.screen+'__'+new) for old,new in ids.items()}
    for language in package.languages:
        data = language.model_dump()
        if data['code'] not in language_map:
            language_map[data['code']] = {**data,'translations':{}}
            candidate['languages'].append(language_map[data['code']])
        for key,value in data['translations'].items():
            target = translate_key(key,prefix_map)
            if target is None:
                raise ValueError('Package contains an unrelated translation')
            language_map[data['code']]['translations'][target] = value
    return Project.model_validate(candidate), ids, []
