# bp_flow_dump.py — 블루프린트 이벤트 흐름을 글로 뽑는 MCP 스크립트 (2026-11-17)
#
# 쓰는 법 (Claude가):
#   1) 맨 아래 JOBS 와 OUTFILE 을 고친다.
#      JOBS = [[그래프 경로, [이벤트 type_id에 들어 있는 글자들 — 비우면 그 그래프의 진입점 전부]], ...]
#      그래프 경로 예: "/Game/_Jelly/Blueprints/BP_Player.BP_Player:EventGraph"
#                      "/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager:UpdateStageSpeed" (함수 그래프)
#   2) 이 파일 내용을 통째로 editor_toolset.toolsets.programmatic.ProgrammaticToolset.execute_tool_script 의
#      script 인자로 보낸다. (그 전에 같은 대화에서 get_execution_environment 를 한 번 불러야 함)
#   3) 결과 파일(OUTFILE)을 device_stage_files 로 가져와 읽는다.
#
# 출력 한 줄 = 실행되는 노드 하나: 노드이름(데이터핀<-어디서, 핀=값)  [노드 번호]
#   흰 실행 핀이 여러 갈래면 "then > / else > / 0 >" 처럼 들여써서 갈래를 보여 줌. (goto …) = 이미 나온 노드로 이어짐
# 주의:
#   - 키보드 입력(InputKey) 노드는 find_nodes(entry_points_only)에 안 잡힘 → 따로 get_node_infos
#   - 60초 응답 제한: 큰 그래프는 JOBS를 나눠서 여러 번 돌림
#   - 읽기만 함 (블루프린트를 고치지 않음). read_graph_dsl 은 빈 이벤트를 만드는 일이 있어서 이걸 씀

import json

BT = 'editor_toolset.toolsets.blueprint.BlueprintTools.'
AT = 'editor_toolset.toolsets.asset.AssetTools.'

def tool(name, args):
    return execute_tool(name, json.dumps(args))

def find_entries(graph):
    return tool(BT + 'find_nodes', {"graph": {"refPath": graph}, "title": "", "entry_points_only": True})["returnValue"]

def infos(refs):
    return tool(BT + 'get_node_infos', {"nodes": [{"refPath": r} for r in refs]})["returnValue"]

def subgraph(ref):
    return tool(BT + 'get_connected_subgraph', {"node": {"refPath": ref}})["returnValue"]

def write_file(path, content):
    return tool(AT + 'write_file', {"file_path": path, "content": content})

def short(t):
    parts = t.split('|')
    return parts[-1] if parts[-1] else t

def is_pure(n):
    for p in n['input_pins'] + n['output_pins']:
        if p['type_id'] == 'Exec':
            return False
    return True

def out_name(n, idx):
    for op in n['output_pins']:
        if op['pin_id']['index_id'] == idx:
            return op['name']
    return '?'

def src_text(c, by_ref, depth):
    s = by_ref.get(c['node']['refPath'])
    if s is None:
        return '?'
    oname = out_name(s, c['index_id'])
    st = short(s['type_id'])
    if is_pure(s):
        ins = [p for p in s['input_pins'] if p['connected_pins'] or (p['value'] not in ('', None))]
        if st.startswith('Get') and not [p for p in ins if p['connected_pins']]:
            return oname
        if depth >= 2:
            return st + '(..).' + oname
        return st + '(' + args_text(s, by_ref, depth + 1) + ')' + ('' if oname in ('ReturnValue', st[3:]) else '.' + oname)
    return st + '.' + oname

def args_text(n, by_ref, depth=0):
    args = []
    for p in n['input_pins']:
        if p['type_id'] == 'Exec':
            continue
        if p['connected_pins']:
            args.append(p['name'] + '<-' + '/'.join(src_text(c, by_ref, depth) for c in p['connected_pins']))
        elif p['value'] not in ('', None) and p['name'] not in ('self',):
            v = p['value']
            if len(v) > 90:
                v = v[:90] + '..'
            args.append(p['name'] + '=' + v)
    return ', '.join(args)

def walk(ref, by_ref, depth, visited, lines, label):
    n = by_ref.get(ref)
    pad = '  ' * depth
    if n is None:
        lines.append(pad + label + '?')
        return
    if ref in visited:
        lines.append(pad + label + '(goto ' + ref.split('.')[-1] + ')')
        return
    visited.add(ref)
    lines.append(pad + label + short(n['type_id']) + '(' + args_text(n, by_ref) + ')  [' + ref.split('.')[-1] + ']')
    outs = [p for p in n['output_pins'] if p['type_id'] == 'Exec' and p['connected_pins']]
    single = len(outs) == 1 and len(outs[0]['connected_pins']) == 1
    for p in outs:
        for c in p['connected_pins']:
            if single:
                walk(c['node']['refPath'], by_ref, depth, visited, lines, '')
            else:
                walk(c['node']['refPath'], by_ref, depth + 1, visited, lines, p['name'] + ' > ')

def dump_graph(graph, wanted, lines):
    entries = find_entries(graph)
    refs = [e['refPath'] for e in entries]
    if not refs:
        return
    inf = infos(refs)
    for n in inf:
        t = n['type_id']
        name = short(t)
        if wanted and not any(w in t for w in wanted):
            continue
        sub = subgraph(n['node']['refPath'])
        by_ref = {x['node']['refPath']: x for x in sub}
        lines.append('')
        lines.append('### ' + graph.split('/')[-1] + ' :: ' + t)
        walk(n['node']['refPath'], by_ref, 0, set(), lines, '')

JOBS = [
    ["/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager:EventGraph", ["BeginPlay", "ShowMainStart", "BeginMainStage"]],
    ["/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager:UpdateStageSpeed", []],
]
OUTFILE = "C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/flows_example.txt"

def run():
    lines = []
    for graph, wanted in JOBS:
        try:
            dump_graph(graph, wanted, lines)
        except Exception as e:
            lines.append('ERR ' + graph + ' ' + str(e))
    write_file(OUTFILE, '\n'.join(lines))
    return {"lines": len(lines)}
