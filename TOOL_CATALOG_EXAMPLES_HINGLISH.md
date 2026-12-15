# Ultron / Zora — tools aur example data (static inventory)

**Scope:** repository ke 83 registered IDs; code/metadata se nikala gaya inventory, runtime ya real-device capability ki guarantee nahi. Examples illustrative hain, actual output/provider/OS/config par depend karega. Kisi example ko automatically execute nahi kiya gaya.

**Safety:** Full-access configuration powerful ho sakta hai. Files, shell, downloads, browser submissions, OS controls, cloud transfer, delete, write aur Git operations review karein; temporary dummy data use karein. Approval behavior policy aur tool arguments se badalta hai—approval aur result manually verify karein. Timeouts/disconnect ke baad pehle actual resource check karein; blindly retry na karein. API abhi authenticated nahi hai.

**P7 correction:** `screenshot(question=...)` bina image path combined capture/analysis ab reject hone ke liye coded hai. Pehle separately approved local capture/review, phir approved existing-image request jo Gemini ko data bhej sakti hai. Registry-flow mocked tests pass hue, lekin security audit incomplete hai; sensitive images par use na karein.

**Format:** Examples source metadata se hain (keyword ya positional); ye illustrative calls hain, direct API contract ki guarantee nahi. Windows paths aur dates ko Arch ke temporary fixtures/current dates se replace karein. Har row ka middle column intended behavior batata hai, successful execution ka proof nahi.

## Files and folders (locate_path turns a name into a path)

| Tool | Static menu ke mutabik | Source example (illustrative) |
|---|---|---|
| `locate_path` | name ('that folder'=last used), ?kind: find a FOLDER by name; choices -> ask which | `locate_path(name='Projects')`<br>`locate_path(name='resume.pdf', kind='file')` |
| `list_contents` | folderpath: files and subfolders | `list_contents(folderpath='D:\SaaS-Builds')` |
| `find_files` | pattern, ?search_root, ?file_type, ?sort: find FILES by name (movie, pdf, song) | `find_files(pattern='demon slayer', search_root='~', file_type='video')`<br>`find_files(pattern='resume', file_type='pdf')` |
| `search_inside_documents` | search_query, ?file_extensions: text inside files | `search_inside_documents(search_query='get_db_connection')` |
| `file_read` | filepath: read a text file | `file_read(filepath='src/App.jsx')` |
| `file_write` | filepath, content: write or patch a file | `file_write(filepath='src/notes.txt', content='Active metrics')` |
| `create_folder` | folderpath | `create_folder(folderpath='D:\backups')` |
| `rename_folder` | old_path, new_path | `rename_folder(old_path='old', new_path='new')` |
| `copy_folder` | source_path, destination_path | `copy_folder(source_path='src', destination_path='backup_src')` |
| `move_folder` | source_path, destination_path | `move_folder(source_path='temp', destination_path='data\temp')` |
| `delete_folder` | folderpath: delete a folder (needs approval) | `delete_folder(folderpath='D:\temp_backup')` |
| `organize_folder` | folderpath: sort files into subfolders by type | `organize_folder(folderpath='D:\Downloads')` |
| `compress_folder` | folderpath, ?archive_format=zip/tar/gztar: zip a folder | `compress_folder(folderpath='src', archive_format='zip')` |
| `extract_zip` | zippath, extract_to | `extract_zip(zippath='src.zip', extract_to='extracted_src')` |
| `convert_file_format` | source_filepath, destination_filepath: JSON<->CSV | `convert_file_format(source_filepath='report.json', destination_filepath='report.csv')` |
| `download_file` | url, save_path | `download_file(url='https://example.com/logo.png', save_path='data\logo.png')` |
| `universal_search` | query: files, tasks, reminders, memories | `universal_search(query='release notes', project_id='personal')` |

## PC and apps

| Tool | Static menu ke mutabik | Source example (illustrative) |
|---|---|---|
| `apps` | action=open/close/running, ?name, ?pid, ?force: installed APPS by name | `apps(action='open', name='WhatsApp')`<br>`apps(action='running')` |
| `pc_control` | action=lock/sleep/restart/shutdown/cancel_shutdown/volume/mute/unmute/brightness/status, ?level | `pc_control(action='lock')`<br>`pc_control(action='volume', level=40)` |
| `file_actions` | action=open/reveal/biggest/recent, ?path, ?ext, ?days: open a FILE/video | `file_actions(action='open', path='resume.pdf')`<br>`file_actions(action='recent', ext='pdf', days=7)` |
| `clipboard` | action=read/write/save, ?text | `clipboard(action='read')`<br>`clipboard(action='write', text='hello')` |
| `screenshot` | capture requires approval; separately review an image, then approve transfer to Gemini using image_path + question | `screenshot()`<br>`screenshot(image_path='~/Pictures/photo.jpg', question='what is this?')` |
| `notify` | message, ?title: desktop pop-up | `notify(message='Build finished')` |
| `routine` | name ('coding mode'), ?action=list: saved steps | `routine(name='coding mode')`<br>`routine(action='list')` |
| `jarvis_actions` | action=log/undo/undo_list/trusted/revoke, ?day, ?id | `jarvis_actions(action='log')`<br>`jarvis_actions(action='undo')` |
| `terminal_run` | command, ?cwd, ?mode=wait/background/status/stop, ?job_id: shell | `terminal_run(command='npm run build')` |
| `system_metrics` | (none): CPU, RAM, disk, uptime | `system_metrics()` |
| `set_volume` | ?level | `set_volume(level=80)` |
| `open_calculator` | (none) | `open_calculator()` |
| `open_chrome` | (none) | `open_chrome()` |
| `open_vscode` | ?path | `open_vscode(path='.')` |
| `show_widget` | widget_id, ?action=open/close/close_all, ?refresh: screen panel (todo, calendar, file_explorer, weather...) | `show_widget(widget_id='calendar')`<br>`show_widget(action='close_all')` |

## Day planning

| Tool | Static menu ke mutabik | Source example (illustrative) |
|---|---|---|
| `manage_reminder` | action=create/list/snooze/dismiss/delete, ?title, ?target_time +10m or ISO, ?reminder_id | `manage_reminder(action='create', type='alarm', title='Git Commit', target_time='10m')`<br>`manage_reminder(action='list')` |
| `manage_task` | action=create/list/update_status/update_priority/delete, ?title, ?priority, ?status, ?due_date, ?task_id | `manage_task(action='create', project_name='TrustQuiz', module_name='Authentication', title='OAuth Setup', priority='high')`<br>`manage_task(action='list', project_name='TrustQuiz')` |
| `manage_note` | action=create/list/search/delete, ?title, ?content, ?query: local notes | `manage_note(action='create', title='Buy milk', content='2 litres, skimmed', tags='shopping')`<br>`manage_note(action='list')` |
| `manage_calendar` | action=create/plan/mark/shift/list/delete, ?title, ?start_time, ?end_time, ?blocks, ?minutes, ?event_id | `manage_calendar(action='create', title='Web Dev', start_time='2026-08-11T14:00:00', end_time='2026-08-11T16:00:00')`<br>`manage_calendar(action='smart_schedule', duration_hours=2.0)` |
| `daily_briefing` | (none): weather, tasks, schedule, news | `daily_briefing()` |
| `manage_memory` | action=search/remember/list/forget/correct, ?content, ?memory_id: past chats, owner facts | `manage_memory(action='remember', project_id='personal', content='Prefers emerald theme')`<br>`manage_memory(action='list', project_id='personal')` |
| `weather_tool` | ?city: live weather and forecast | `weather_tool(city='Kolkata')`<br>`weather_tool(latitude=22.57, longitude=88.36)` |

## Web

| Tool | Static menu ke mutabik | Source example (illustrative) |
|---|---|---|
| `google_search` | query: live web results to answer from | `google_search(query='latest AI news')`<br>`google_search(query='Vite React 19 config', open_in_browser=True)` |
| `fetch_page` | url, ?max_chars: fetch a page directly, readable text | `fetch_page(url='https://docs.python.org/3/whatsnew/3.13.html')`<br>`fetch_page(url='https://example.com/article', max_chars=12000)` |
| `news_search` | ?query, ?count<=10: current headlines | `news_search(query='generative AI startup funding')`<br>`news_search(count=10)` |
| `tavily_research` | query: deeper multi-source research | `tavily_research(query='latest AI agents frameworks')` |
| `read_current_page` | ?url, ?which: text of open tab or url | `read_current_page()`<br>`read_current_page(url='https://example.com')` |
| `open_url` | url: open a website | `open_url(url='https://github.com')` |
| `open_new_tab` | url | `open_new_tab(url='https://stackoverflow.com')` |
| `refresh_page` | (none) | `refresh_page()` |
| `browser_back` | (none) | `browser_back()` |
| `browser_forward` | (none) | `browser_forward()` |
| `close_tab` | ?which: tab in front or by name | `close_tab()`<br>`close_tab(which='youtube')` |
| `close_browser` | (none): all tabs | `close_browser()` |
| `browser_tabs` | ?action=list/switch/mute/unmute/sleep/reopen/dedupe/history, ?which | `browser_tabs()`<br>`browser_tabs(action='switch', which='youtube')` |
| `browser_page` | action=look/click/type/scroll, ?target, ?text, ?submit: hands inside the open page | `browser_page(action='look')`<br>`browser_page(action='click', target='3')` |
| `image_search` | query: open an image search | `image_search(query='matte black radial background')` |
| `video_search` | query: open a YouTube search | `video_search(query='React 19 hooks deep dive')` |
| `reddit_search` | query | `reddit_search(query='PostgreSQL vs MongoDB for startup')` |
| `stackoverflow_search` | query | `stackoverflow_search(query='asyncio task timeout exception')` |
| `github_search` | query: open a GitHub search | `github_search(query='fastapi clean architecture')` |
| `world_monitor` | endpoint=list_earthquakes/list_market_quotes/get_fear_greed_index/get_country_risk/get_internet_outages/get_oil_opec_prices/list_protests/list_military_flights | `world_monitor(endpoint='list_earthquakes', parameters={'min_magnitude': 6.0})`<br>`world_monitor(endpoint='list_market_quotes')` |

## Music

| Tool | Static menu ke mutabik | Source example (illustrative) |
|---|---|---|
| `spotify_play` | query: a song | `spotify_play(query='Starboy The Weeknd')` |
| `spotify_playlist` | playlist_name | `spotify_playlist(playlist_name='Chill Lofi Beats')` |
| `spotify_search_artist` | query: an artist | `spotify_search_artist(query='A.R. Rahman')` |
| `spotify_pause` | (none) | `spotify_pause()` |
| `spotify_resume` | (none) | `spotify_resume()` |
| `spotify_next` | (none) | `spotify_next()` |
| `spotify_prev` | (none) | `spotify_prev()` |
| `spotify_set_volume` | ?level 0-100 | `spotify_set_volume(level=75)` |
| `spotify_current_track` | (none) | `spotify_current_track()` |
| `open_spotify` | (none) | `open_spotify()` |
| `play_music` | filepath: play a local audio file | `play_music(filepath='music/song.mp3')` |
| `pause_music` | (none): pause any player, browser too | `pause_music()` |
| `resume_music` | (none) | `resume_music()` |
| `next_track` | (none) | `next_track()` |
| `previous_track` | (none) | `previous_track()` |
| `stop_music` | (none) | `stop_music()` |
| `current_track` | (none) | `current_track()` |

## Code and developer

| Tool | Static menu ke mutabik | Source example (illustrative) |
|---|---|---|
| `git_status` | ?directory: branch and changed files | `git_status(directory='.')` |
| `git_clone` | url, ?directory: clone a repository | `git_clone(url='https://github.com/org/repo.git', directory='repos')` |
| `github_integration` | action=commit_push/create_repo/create_pr/list_issues/search_code, ?repo_name, ?commit_message | `github_integration(action='commit_push', commit_message='feat: optimize voice')` |
| `optimize_code` | filepath: review and improve a source file | `optimize_code(filepath='backend/app/main.py', optimization_type='solid', apply_changes=False)` |
| `semantic_code_graph` | ?query_type=build/search/callers/dependencies/summary, ?target_symbol | `semantic_code_graph(query_type='summary')`<br>`semantic_code_graph(query_type='callers', target_symbol='get_db_connection')` |
| `security_scan` | scan for leaked secrets and risky processes | `security_scan(scan_workspace_secrets=True, scan_active_processes=True)` |
| `database_restore` | backup_path: restore Ultron's database | `database_restore(backup_path='data/memory/backups/ultron_....db')` |


## Example data aur expected behavior (synthetic; actual output nahi)
| Data | Example | Expected behavior / limit |
|---|---|---|
| Project scope | `personal` ya configured project ID | Agle chat/voice request mein selected ID; separate widgets apna scope rakh sakte hain. Yeh sandbox nahi hai. |
| Local file | temporary `~/test-ultron/notes.txt` with `Hello` | Allowed read se actual contents; absent/blocked par clear error. Write/delete destructive ho sakte hain. |
| Reminder | `Paani piyo`, target `+10m` | Valid create se stored reminder; OS notification delivery separately dependent hai. |
| Memory | `Prefers emerald theme`, project `personal` | Remember/list mein stored entry; provenance sirf supplied context dikhaata hai, usage ka proof nahi. Delete backup/history deletion ki guarantee nahi. |
| Screenshot | reviewed dummy image path aur question | Registry flow mein exact byte hash ke liye separate approval; Gemini transfer se pehle recheck. Direct internal tool invocation ka bypass risk aur no built-in visual preview. |
| Action progress | session ID, action ID, state, sequence | Received/replayed events ke hisaab se timeline; disconnect par outcome unknown reh sakta hai. |
| Voice | `hi-IN` recognition, selected response language | Browser/mic/provider support ho to processing; permission ya service failure mein text fallback. Real device acceptance pending. |
| Resource sample | explicitly chosen own-process PID | One-core CPU percent aur process RSS print; shared pages double-count ho sakti hain; performance benchmark nahi. |

## User-level examples (dummy inputs only)
- **Files:** “Mere temporary project mein README padho.” Expected: allowed path par actual read ka result; missing/blocked path par error, invented content nahi.
- **Reminder:** “10 minute baad paani peene ka reminder set karo.” Expected: stored reminder ka response; device/browser notification delivery platform aur settings par depend.
- **Coding:** “Is temporary project ka Git status dikhao; kuch badlo mat.” Expected: reported status. A natural-language read-only request isolation enforce nahi karti; current mission feature read-only sandbox nahi hai.
- **Web:** “Python documentation search karo.” Expected: available provider/browser ka result ya clear failure. External content ko instructions nahi maana jaana chahiye.
- **Risky change:** “Is dummy file ko overwrite karo.” Expected: current policy ke mutabik exact approval where required; no means pending action execute nahi hona chahiye, pehle hue effects undo ka claim nahi.
- **Voice:** “Hey Ultron, weather dikhao.” Expected only if browser speech, network/provider and permissions work; recognition locale separate hai aur mixed language guaranteed nahi.
- **Privacy:** “Yeh dummy image samjhao.” Expected desired behavior: explicit transfer approval before a provider sees image. Registry approval bytes ke SHA-256 ko bind karke confirmation aur transfer par recheck karti hai; mocked denial aur file-swap tests pass hue. Direct internal invocation registry gate bypass kar sakta hai; no full audit or in-app preview.

## What a correct assistant should report
Start/approval/result states actual events se; unknown ho to “unknown”; other sessions ka status na bolna; model output ko verified task completion na banana; no secret text in progress; no blind retry. Coverage and authenticated access are not yet complete.
