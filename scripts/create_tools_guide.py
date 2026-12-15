import ast
from pathlib import Path

root=Path(__file__).resolve().parents[1]
tree=ast.parse((root/'backend/app/tools/tool_registry.py').read_text())
registry={}
for n in ast.walk(tree):
    if isinstance(n,ast.Assign) and any(isinstance(t,ast.Attribute) and t.attr=='_lazy_tools' for t in n.targets) and isinstance(n.value,ast.Dict):
        registry={ast.literal_eval(k):ast.literal_eval(v) for k,v in zip(n.value.keys,n.value.values)}
menu=[]
for n in ast.parse((root/'backend/app/tools/tool_catalog.py').read_text()).body:
    if isinstance(n,ast.AnnAssign) and isinstance(n.target,ast.Name) and n.target.id=='TOOL_MENU':
        menu=ast.literal_eval(n.value)

def examples(module,cls):
    path=root.joinpath(*module.split('.')).with_suffix('.py')
    try:
        mod=ast.parse(path.read_text())
    except Exception:
        return []
    for node in mod.body:
        if isinstance(node,ast.ClassDef) and node.name==cls:
            for call in ast.walk(node):
                if isinstance(call,ast.Call):
                    # Some tools pass examples as the eighth positional BaseTool argument.
                    if len(call.args) >= 8 and isinstance(call.func, ast.Attribute) and call.func.attr == '__init__':
                        try:
                            value = ast.literal_eval(call.args[7])
                            if isinstance(value, list) and all(isinstance(x, str) for x in value):
                                return value[:2]
                        except (ValueError, TypeError):
                            pass
                    for kw in call.keywords:
                        if kw.arg=='usage_examples':
                            try:
                                value=ast.literal_eval(kw.value)
                                return [str(x) for x in value if isinstance(x,str)][:2] if isinstance(value,list) else []
                            except (ValueError,TypeError):
                                pass
    return []

def safe(text):
    return str(text).replace('|','/').replace('\n',' ').replace('`',"'")

lines=['# Ultron / Zora — tools aur example data (static inventory)',
       '',f'**Scope:** repository ke {len(registry)} registered IDs; code/metadata se nikala gaya inventory, runtime ya real-device capability ki guarantee nahi. Examples illustrative hain, actual output/provider/OS/config par depend karega. Kisi example ko automatically execute nahi kiya gaya.',
       '', '**Safety:** Full-access configuration powerful ho sakta hai. Files, shell, downloads, browser submissions, OS controls, cloud transfer, delete, write aur Git operations review karein; temporary dummy data use karein. Approval behavior policy aur tool arguments se badalta hai—approval aur result manually verify karein. Timeouts/disconnect ke baad pehle actual resource check karein; blindly retry na karein. API abhi authenticated nahi hai.',
       '', '**P7 correction:** `screenshot(question=...)` bina image path combined capture/analysis ab reject hone ke liye coded hai. Pehle separately approved local capture/review, phir approved existing-image request jo Gemini ko data bhej sakti hai. Registry-flow mocked tests pass hue, lekin security audit incomplete hai; sensitive images par use na karein.',
       '', '**Format:** Examples source metadata se hain (keyword ya positional); ye illustrative calls hain, direct API contract ki guarantee nahi. Windows paths aur dates ko Arch ke temporary fixtures/current dates se replace karein. Har row ka middle column intended behavior batata hai, successful execution ka proof nahi.', '']
seen=set()
for group,items in menu:
    lines.extend([f'## {safe(group)}','','| Tool | Static menu ke mutabik | Source example (illustrative) |','|---|---|---|'])
    for name,hint in items:
        if name not in registry: continue
        seen.add(name); module,cls=registry[name]
        ex=examples(module,cls)
        example='<br>'.join('`'+safe(x)+'`' for x in ex) if ex else 'No static example — source inspect karein.'
        lines.append(f'| `{safe(name)}` | {safe(hint)} | {example} |')
    lines.append('')
extra=sorted(set(registry)-seen)
if extra:
    lines+=['## Other registered tools','','| Tool | Source | Source example (illustrative) |','|---|---|---|']
    for name in extra:
        module,cls=registry[name]; ex=examples(module,cls)
        example='<br>'.join('`'+safe(x)+'`' for x in ex) if ex else 'No static example — source inspect karein.'
        lines.append(f'| `{safe(name)}` | `{safe(module)}.{safe(cls)}` | {example} |')
lines += ['', '## Example data aur expected behavior (synthetic; actual output nahi)',
          '| Data | Example | Expected behavior / limit |', '|---|---|---|',
          '| Project scope | `personal` ya configured project ID | Agle chat/voice request mein selected ID; separate widgets apna scope rakh sakte hain. Yeh sandbox nahi hai. |',
          '| Local file | temporary `~/test-ultron/notes.txt` with `Hello` | Allowed read se actual contents; absent/blocked par clear error. Write/delete destructive ho sakte hain. |',
          '| Reminder | `Paani piyo`, target `+10m` | Valid create se stored reminder; OS notification delivery separately dependent hai. |',
          '| Memory | `Prefers emerald theme`, project `personal` | Remember/list mein stored entry; provenance sirf supplied context dikhaata hai, usage ka proof nahi. Delete backup/history deletion ki guarantee nahi. |',
          '| Screenshot | reviewed dummy image path aur question | Registry flow mein exact byte hash ke liye separate approval; Gemini transfer se pehle recheck. Direct internal tool invocation ka bypass risk aur no built-in visual preview. |',
          '| Action progress | session ID, action ID, state, sequence | Received/replayed events ke hisaab se timeline; disconnect par outcome unknown reh sakta hai. |',
          '| Voice | `hi-IN` recognition, selected response language | Browser/mic/provider support ho to processing; permission ya service failure mein text fallback. Real device acceptance pending. |',
          '| Resource sample | explicitly chosen own-process PID | One-core CPU percent aur process RSS print; shared pages double-count ho sakti hain; performance benchmark nahi. |',
          '', '## User-level examples (dummy inputs only)',
          '- **Files:** “Mere temporary project mein README padho.” Expected: allowed path par actual read ka result; missing/blocked path par error, invented content nahi.',
          '- **Reminder:** “10 minute baad paani peene ka reminder set karo.” Expected: stored reminder ka response; device/browser notification delivery platform aur settings par depend.',
          '- **Coding:** “Is temporary project ka Git status dikhao; kuch badlo mat.” Expected: reported status. A natural-language read-only request isolation enforce nahi karti; current mission feature read-only sandbox nahi hai.',
          '- **Web:** “Python documentation search karo.” Expected: available provider/browser ka result ya clear failure. External content ko instructions nahi maana jaana chahiye.',
          '- **Risky change:** “Is dummy file ko overwrite karo.” Expected: current policy ke mutabik exact approval where required; no means pending action execute nahi hona chahiye, pehle hue effects undo ka claim nahi.',
          '- **Voice:** “Hey Ultron, weather dikhao.” Expected only if browser speech, network/provider and permissions work; recognition locale separate hai aur mixed language guaranteed nahi.',
          '- **Privacy:** “Yeh dummy image samjhao.” Expected desired behavior: explicit transfer approval before a provider sees image. Registry approval bytes ke SHA-256 ko bind karke confirmation aur transfer par recheck karti hai; mocked denial aur file-swap tests pass hue. Direct internal invocation registry gate bypass kar sakta hai; no full audit or in-app preview.',
          '', '## What a correct assistant should report',
          'Start/approval/result states actual events se; unknown ho to “unknown”; other sessions ka status na bolna; model output ko verified task completion na banana; no secret text in progress; no blind retry. Coverage and authenticated access are not yet complete.', '']
(root/'TOOL_CATALOG_EXAMPLES_HINGLISH.md').write_text('\n'.join(lines),encoding='utf-8')
print('Registry entries:',len(registry),'categorized:',len(seen),'uncategorized:',len(extra),'guide:',root/'TOOL_CATALOG_EXAMPLES_HINGLISH.md')
