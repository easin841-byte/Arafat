import shutil
p = "app.py"
shutil.copy(p, "app.py.bak")
s = open(p, encoding="utf-8").read()

def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        print("FAIL (found %d times):" % n, old[:60])
        raise SystemExit(1)
    s = s.replace(old, new)

rep('''    bot_state.creating = True
    bot_state.create_progress = []''',
'''    global _active_launches
    _active_launches += 1
    bot_state.creating = True
    bot_state.create_progress = []''')

rep('''    finally:
        bot_state.creating = False
        bot_state.create_meta["active"] = False''',
'''    finally:
        _active_launches = max(0, _active_launches - 1)
        if _active_launches == 0:
            bot_state.creating = False
            bot_state.create_meta["active"] = False''')

rep('''        accounts = await loop.run_in_executor(
            None,
            lambda: AccountGenerator.generate_batch(
                count=count,
                region=region,
                prefix=password_prefix,
                active_mode=True,
                callback=_prog
            )
        )''',
'''        accounts = await asyncio.wait_for(loop.run_in_executor(
            None,
            lambda: AccountGenerator.generate_batch(
                count=count,
                region=region,
                prefix=password_prefix,
                active_mode=True,
                callback=_prog
            )
        ), timeout=240)''')

rep('''async def api_start_guild(request):''',
'''_active_launches = 0
_user_launching = set()
_launch_sem = None
MAX_PARALLEL_LAUNCH = 3


async def _run_launch(username, region, guild_id, count):
    global _launch_sem
    if _launch_sem is None:
        _launch_sem = asyncio.Semaphore(MAX_PARALLEL_LAUNCH)
    ok = False
    try:
        async with _launch_sem:
            res = await create_four_accounts(region, guild_id, count, "JXE", owner_username=username)
            ok = bool(res)
    except Exception as e:
        bot_state.log(f"[ERR] launch task failed: {e}", "info")
    finally:
        _user_launching.discard(username)
        if not ok:
            try:
                users = load_users()
                if username in users:
                    users[username]["credits"] = users[username].get("credits", 0) + count
                    save_users(users)
                    bot_state.log(f"[REFUND] {count} credits returned to {username}", "info")
            except Exception:
                pass


async def api_start_guild(request):''')

rep('''    if bot_state.creating:
        return aiohttp.web.json_response({"ok": False, "error": "Another squad launch is already in progress. Wait a moment and retry."})
    users = load_users()''',
'''    if s["username"] in _user_launching:
        return aiohttp.web.json_response({"ok": False, "error": "Your previous launch is still running. Please wait."})
    users = load_users()''')

rep('''    asyncio.create_task(create_four_accounts(region, guild_id, count, "JXE", owner_username=s["username"]))''',
'''    _user_launching.add(s["username"])
    asyncio.create_task(_run_launch(s["username"], region, guild_id, count))''')

open(p, "w", encoding="utf-8").write(s)
print("OK - patched")
