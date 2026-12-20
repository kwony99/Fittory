# build_wind_ns.py - the Niagara systems of the drone's wind attack (12/06, HANDOFF.md 34).
# NOT editor Python: a ProgrammaticToolset script (sandbox, only execute_tool + json/math/re). Run it with the MCP tool
#   editor_toolset.toolsets.programmatic.ProgrammaticToolset.execute_tool_script  {"script": <this file's text>}
# after setting WHAT below ('rotor' or 'dust'). First run makes the system; later runs set the values below on it again
# (it is referenced by BP_Drone / BP_BossArena, so it is never deleted).
#   NS_BossWind_Rotor: one emitter 'Streaks' - thin white streaks blowing out of one rotor along the component's +Z
#     (BP_Drone WindFx_* turn +Z toward the drone's nose = toward the bunny while it leans -45)
#   NS_BossWind_Dust: 'Dust' floor puffs, 'Debris' dark specks, 'Gusts' long streaks - all blow toward the component's -X
#     (BP_BossArena WindDust sits behind the bunny with rotation 0 = blows toward the camera)
# Both: system / emitters loop for ever, Deactivate = no new particles, the rest die by their life (Inactive Response Complete).
# Colour + size of every particle come from a Set Parameters module (HLSL on Particles.NormalizedAge / MaterialRandom).
import json

WHAT = 'rotor'
FX = '/Game/_Jelly/FX/'
T = 'NiagaraToolsets.NiagaraToolset_System.'
EN = '/Niagara/Enums/'
TEMPLATE_SYS = '/Niagara/DefaultAssets/Templates/Systems/DirectionalBurst.DirectionalBurst'
FOUNTAIN = '/Niagara/DefaultAssets/Templates/Emitters/Fountain.Fountain'
LOG = []

def call(n, a):
    return execute_tool(T + n, json.dumps(a))['returnValue']
def ref(ns, em='', sc='', mod='', inp=None, ri=-1):
    return {'system': {'refPath': ns}, 'emitterName': em, 'scriptName': sc, 'moduleName': mod, 'rendererIndex': ri, 'inputNameStack': inp or []}
def F(v):
    return {'struct': {'refPath': '/Script/Niagara.NiagaraFloat'}, 'value': {'value': float(v)}}
def B(v):
    return {'struct': {'refPath': '/Script/Niagara.NiagaraBool'}, 'value': {'value': -1 if v else 0}}
def V3(x, y, z):
    return {'struct': {'refPath': '/Script/CoreUObject.Vector3f'}, 'value': {'x': float(x), 'y': float(y), 'z': float(z)}}
def E(path, name):
    return {'struct': {'refPath': '/Script/NiagaraEditor.NiagaraExt_StackInputData_Enum'},
            'value': {'enum': {'refPath': path}, 'enumName': name, 'displayName': ''}}
def H(expr):
    return {'struct': {'refPath': '/Script/NiagaraEditor.NiagaraExt_StackInputData_HlslExpression'}, 'value': {'hlslExpression': expr}}
def setin(ns, em, sc, mod, stack, data):
    r = call('SetStackInputData', {'stackInputRef': ref(ns, em, sc, mod, stack), 'inputData': data})
    v = r['value'] if 'value' in r else r
    LOG.append([em, mod, '/'.join(stack), json.dumps(v)[:120]])
    return v
INFINITE = E(EN + 'ENiagara_EmitterStateOptions.ENiagara_EmitterStateOptions', 'ENiagara_EmitterStateOptions::NewEnumerator0')
LIFE_RANDOM = E(EN + 'ENiagara_LifetimeMode.ENiagara_LifetimeMode', 'ENiagara_LifetimeMode::NewEnumerator1')
SHAPES = EN + 'Location/ENiagara_LocationShapes.ENiagara_LocationShapes'

def shape_names(ns, em):
    # which NewEnumeratorN is which shape (set each, read the stored display name), then back to Sphere
    names = {}
    for k in range(6):
        try:
            v = setin(ns, em, 'ParticleSpawnScript', 'ShapeLocation', ['Shape Primitive'], E(SHAPES, 'ENiagara_LocationShapes::NewEnumerator%d' % k))
            names[v['displayName']] = 'ENiagara_LocationShapes::NewEnumerator%d' % k
        except Exception as ex:
            break
    return names

UPDATE = {}
def new_system(name):
    # first run: make the system from the template. Later runs: change the values of the emitters that are there (the system is
    # referenced by BP_Drone / BP_BossArena, so it is never deleted and made again)
    ns = FX + name + '.' + name
    if execute_tool('editor_toolset.toolsets.asset.AssetTools.exists', json.dumps({'path': FX + name}))['returnValue']:
        UPDATE[ns] = [e['emitterName'] for e in call('GetSystemSummary', {'system': {'refPath': ns}})['emitters']]
        return ns, []
    call('CreateNiagaraSystem', {'assetName': name, 'assetPath': FX[:-1], 'templateSystem': {'refPath': TEMPLATE_SYS}})
    old = [e['emitterName'] for e in call('GetSystemSummary', {'system': {'refPath': ns}})['emitters']]
    setin(ns, '', 'SystemUpdateScript', 'SystemState', ['Loop Behavior'], INFINITE)
    return ns, old
def set_params_module(ns, em):
    t = call('GetScriptStackTopology', {'scriptRef': ref(ns, em, 'ParticleUpdateScript')})
    m = [x['moduleName'] for x in t['modules'] if x['bIsSetParametersModule']]
    if len(m) != 1:
        raise RuntimeError('%s: %d Set Parameters modules' % (em, len(m)))
    return m[0]

def fountain(ns, em, spec):
    """spec: rate, life (min, max), radius, shape (display name) + shape inputs, speed (min, max), axis, cone, drag,
       color / size HLSL, material, gravity (None = off)"""
    upd = ns in UPDATE and em in UPDATE[ns]
    if not upd:
        call('AddEmitter', {'system': {'refPath': ns}, 'templateEmitter': {'refPath': FOUNTAIN}, 'emitterName': em})
    setin(ns, em, 'EmitterUpdateScript', 'EmitterState', ['Loop Behavior'], INFINITE)
    setin(ns, em, 'EmitterUpdateScript', 'SpawnRate', ['SpawnRate'], F(spec['rate']))
    setin(ns, em, 'ParticleSpawnScript', 'InitializeParticle', ['Lifetime Mode'], LIFE_RANDOM)
    setin(ns, em, 'ParticleSpawnScript', 'InitializeParticle', ['Lifetime Min'], F(spec['life'][0]))
    setin(ns, em, 'ParticleSpawnScript', 'InitializeParticle', ['Lifetime Max'], F(spec['life'][1]))
    setin(ns, em, 'ParticleSpawnScript', 'InitializeParticle', ['Write Material Random'], B(True))
    if spec.get('shape') and not upd:
        sn = shape_names(ns, em)
        LOG.append(['shapes', sn])
        key = [k for k in sn if spec['shape'].lower() in k.lower()]
        if not key:
            raise RuntimeError('shape %s not in %s' % (spec['shape'], sn))
        setin(ns, em, 'ParticleSpawnScript', 'ShapeLocation', ['Shape Primitive'], E(SHAPES, sn[key[0]]))
    if spec.get('offset'):
        setin(ns, em, 'ParticleSpawnScript', 'InitializeParticle', ['UsePositionOffset'], B(True))
        setin(ns, em, 'ParticleSpawnScript', 'InitializeParticle', ['Position Offset'], V3(*spec['offset']))
    for k, v in spec.get('shape_in', []):
        setin(ns, em, 'ParticleSpawnScript', 'ShapeLocation', k, v)
    setin(ns, em, 'ParticleSpawnScript', 'AddVelocity', ['Velocity Speed', 'Minimum'], F(spec['speed'][0]))
    setin(ns, em, 'ParticleSpawnScript', 'AddVelocity', ['Velocity Speed', 'Maximum'], F(spec['speed'][1]))
    setin(ns, em, 'ParticleSpawnScript', 'AddVelocity', ['Cone Axis'], V3(*spec['axis']))
    setin(ns, em, 'ParticleSpawnScript', 'AddVelocity', ['Cone Angle'], F(spec['cone']))
    if spec.get('gravity') is None:
        call('SetModuleEnabled', {'moduleRef': ref(ns, em, 'ParticleUpdateScript', 'GravityForce'), 'bEnabled': False})
    else:
        call('SetModuleEnabled', {'moduleRef': ref(ns, em, 'ParticleUpdateScript', 'GravityForce'), 'bEnabled': True})
        setin(ns, em, 'ParticleUpdateScript', 'GravityForce', ['Gravity'], V3(0, 0, spec['gravity']))
    setin(ns, em, 'ParticleUpdateScript', 'Drag', ['Drag'], F(spec['drag']))
    call('SetModuleEnabled', {'moduleRef': ref(ns, em, 'ParticleUpdateScript', 'ScaleColor'), 'bEnabled': False})
    if upd:
        sp = set_params_module(ns, em)
    else:
        m = call('AddSetParametersModule', {'moduleLocationRef': ref(ns, em, 'ParticleUpdateScript'), 'parameters': [
            {'variable': {'name': 'Particles.Color', 'type': {'classStructOrEnum': {'refPath': '/Script/CoreUObject.LinearColor'}}}},
            {'variable': {'name': 'Particles.SpriteSize', 'type': {'classStructOrEnum': {'refPath': '/Script/CoreUObject.Vector2f'}}}}]})
        sp = m['moduleName']
    setin(ns, em, 'ParticleUpdateScript', sp, ['Particles.Color'], H(spec['color']))
    setin(ns, em, 'ParticleUpdateScript', sp, ['Particles.SpriteSize'], H(spec['size']))
    rd = {'Material': {'refPath': spec['material']}, 'bCastShadows': False}
    if spec.get('aligned'):
        rd['Alignment'] = 'VelocityAligned'
        rd['FacingMode'] = 'FaceCamera'
    call('SetRendererData', {'renderer': ref(ns, em, '', '', [], 0), 'rendererData': {'propertyValues': json.dumps(rd)}})

def finish(ns, old):
    for e in old:
        execute_tool(T + 'RemoveEmitter', json.dumps({'emitterToRemove': ref(ns, e)}))
    st = call('GetSystemCompileState', {'system': {'refPath': ns}})
    try:
        saved = execute_tool('editor_toolset.toolsets.asset.AssetTools.save_assets', json.dumps({'asset_paths': [ns.split('.')[0]]}))['returnValue']
    except Exception as ex:
        saved = 'save failed ' + str(ex)[:200]
    s = call('GetSystemSummary', {'system': {'refPath': ns}})
    return {'system': ns, 'emitters': [e['emitterName'] for e in s['emitters']], 'compile': st['aggregateStatus'],
            'errors': st['bHasErrors'], 'warnings': st['bHasWarnings'], 'saved': saved}

STREAK_MAT = FX + 'M_FX_WindStreak.M_FX_WindStreak'
SMOKE_MAT = FX + 'M_FX_ImpactSmoke.M_FX_ImpactSmoke'

def build_rotor():
    ns, old = new_system('NS_BossWind_Rotor')
    fountain(ns, 'Streaks', {
        'rate': 26, 'life': (0.35, 0.55), 'speed': (1100, 1600), 'axis': (0, 0, 1), 'cone': 16, 'drag': 0.4,
        'shape_in': [(['Sphere Radius'], F(26))],                     # x owner scale 2 = about the rotor disc
        'color': 'float4(1.0,1.0,1.0,0.24*saturate(Particles.NormalizedAge*7.0)*(1.0-Particles.NormalizedAge))',
        'size': 'float2(5.0+5.0*Particles.MaterialRandom,(80.0+100.0*Particles.MaterialRandom)*saturate(0.35+Particles.NormalizedAge*3.0))',
        'material': STREAK_MAT, 'aligned': True})
    return finish(ns, old)

def build_dust():
    ns, old = new_system('NS_BossWind_Dust')
    # floor dust: a low wide box behind the bunny, rolling toward the camera (-X), a little upward
    fountain(ns, 'Dust', {
        'rate': 14, 'life': (0.8, 1.2), 'speed': (380, 650), 'axis': (-1, 0, 0.12), 'cone': 14, 'drag': 0.8, 'shape': 'Box',
        'shape_in': [(['Box Size'], V3(260, 520, 30))],
        'color': 'float4(0.36,0.31,0.26,0.25*saturate(Particles.NormalizedAge*5.0)*pow(1.0-Particles.NormalizedAge,1.2))',
        'size': 'float2(1.0,1.0)*((80.0+140.0*pow(Particles.NormalizedAge,0.7))*(0.75+0.5*Particles.MaterialRandom))',
        'material': SMOKE_MAT})
    # small dark specks kicked up off the floor
    fountain(ns, 'Debris', {
        'rate': 22, 'life': (0.5, 0.9), 'speed': (700, 1100), 'axis': (-1, 0, 0.35), 'cone': 18, 'drag': 0.3, 'gravity': -700.0,
        'shape': 'Box', 'shape_in': [(['Box Size'], V3(220, 480, 20))],
        'color': 'float4(0.09,0.08,0.07,0.9*saturate(Particles.NormalizedAge*8.0)*(1.0-pow(Particles.NormalizedAge,3.0)))',
        'size': 'float2(1.0,1.0)*(6.0+7.0*Particles.MaterialRandom)',
        'material': SMOKE_MAT})
    # long streaks passing the bunny at its height
    fountain(ns, 'Gusts', {
        'rate': 6, 'life': (0.3, 0.45), 'speed': (1400, 1900), 'axis': (-1, 0, 0), 'cone': 3, 'drag': 0.0, 'shape': 'Box',
        'shape_in': [(['Box Size'], V3(200, 600, 170))], 'offset': (0, 0, 105),
        'color': 'float4(1.0,1.0,1.0,0.25*saturate(Particles.NormalizedAge*6.0)*(1.0-Particles.NormalizedAge))',
        'size': 'float2(8.0+6.0*Particles.MaterialRandom,250.0+200.0*Particles.MaterialRandom)',
        'material': STREAK_MAT, 'aligned': True})
    return finish(ns, old)

def run():
    out = {'update': False}
    try:
        out['result'] = build_rotor() if WHAT == 'rotor' else build_dust()
        out['update'] = list(UPDATE.keys())
    except Exception as ex:
        out['error'] = str(ex)[:1500]
    out['log'] = LOG[-60:]
    return out
