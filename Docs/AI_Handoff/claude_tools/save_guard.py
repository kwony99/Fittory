# save_guard.py - keeps the user's own save files safe around Claude's Play tests (2026-11-24, HANDOFF 18)
# Before a test that deletes or writes save slots (pie_locker_test.py LOCKER_PRE deletes 'Locker'):
#   py SAVE_GUARD='backup'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/save_guard.py',encoding='utf-8').read())
#   -> copies Saved/SaveGames/*.sav to Saved/ClaudeSurvey/save_backup/ and writes list.json (the .sav files that existed).
#      A backup that is still there is kept: a second 'backup' before 'restore' must not overwrite the user's files with test data.
# After the test (Play stopped):
#   py SAVE_GUARD='restore'; exec(...)   -> puts the backup back, deletes .sav files the test made, removes the backup
#   py SAVE_GUARD='status'; exec(...)    -> what is in SaveGames and in the backup
# Log 'CLAUDE| SVG'
import unreal, os, json, shutil, traceback
def _SL(*a):
    unreal.log('CLAUDE| SVG ' + ' '.join(str(x) for x in a))
try:
    SAVE_GUARD
except NameError:
    SAVE_GUARD = 'status'
_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
_SAVED = _ROOT + 'Saved/SaveGames/'
_BAK = _ROOT + 'Saved/ClaudeSurvey/save_backup/'
def _savs(d):
    try:
        return sorted(f for f in os.listdir(d) if f.lower().endswith('.sav'))
    except Exception:
        return []
try:
    if SAVE_GUARD == 'backup':
        if os.path.exists(_BAK + 'list.json'):
            _SL('backup already there (kept, not overwritten)', json.load(open(_BAK + 'list.json', encoding='utf-8')))
        else:
            os.makedirs(_BAK, exist_ok=True)
            had = _savs(_SAVED)
            for f in had:
                shutil.copy2(_SAVED + f, _BAK + f)
            json.dump(had, open(_BAK + 'list.json', 'w', encoding='utf-8'))
            _SL('backup', had)
    elif SAVE_GUARD == 'restore':
        if not os.path.exists(_BAK + 'list.json'):
            _SL('no backup - nothing to restore')
        else:
            had = json.load(open(_BAK + 'list.json', encoding='utf-8'))
            made = [f for f in _savs(_SAVED) if f not in had]
            for f in made:
                os.remove(_SAVED + f)
            os.makedirs(_SAVED, exist_ok=True)
            for f in had:
                shutil.copy2(_BAK + f, _SAVED + f)
                os.remove(_BAK + f)
            os.remove(_BAK + 'list.json')
            _SL('restored', had, 'deleted test files', made)
    _SL('status SaveGames', [(f, os.path.getsize(_SAVED + f)) for f in _savs(_SAVED)], 'backup', _savs(_BAK))
except Exception:
    _SL('ERR', traceback.format_exc().replace('\n', ' / '))
