"""Live check of custom_components/tonal/api.py: password login, API calls, refresh-token grant.
Usage: python live_login_test.py   (prompts for email/password; never prints tokens)"""
import asyncio, importlib.util, os, sys, types
from getpass import getpass

import aiohttp

base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "custom_components", "tonal")
pkg = types.ModuleType("tonal"); pkg.__path__ = [base]; sys.modules["tonal"] = pkg
for name in ("const", "api"):
    spec = importlib.util.spec_from_file_location(f"tonal.{name}", os.path.join(base, f"{name}.py"))
    mod = importlib.util.module_from_spec(spec); sys.modules[f"tonal.{name}"] = mod; spec.loader.exec_module(mod)
from tonal.api import TonalClient


def ok(msg): print(f"  PASS  {msg}")


async def main():
    email = os.environ.get("TONAL_EMAIL") or input("Tonal email: ").strip()
    password = os.environ.get("TONAL_PASSWORD") or getpass("Tonal password: ")
    async with aiohttp.ClientSession() as s:
        c = TonalClient(s, email, password)
        print("1. Password grant")
        await c.login(); ok(f"got id_token; refresh_token {'present' if c.refresh_token else 'MISSING'}")

        print("2. API calls with Bearer id_token")
        u = await c.userinfo(); uid = u["id"]; ok(f"userinfo -> user {uid[:8]}…  ({u.get('username')})")
        p = await c.profile(uid); ok(f"profile -> totalWorkouts={p.get('totalWorkouts')} streak={p.get('currentStreak', {}).get('currentStreak')}")
        w = await c.recent_workouts(uid, 3)
        ok("latest 3 workouts -> " + "; ".join(f"{x.get('workoutTitle')!r} {x.get('beginTime', '')[:10]}" for x in w) if w else "no workouts")
        sc = await c.strength_scores_current(uid)
        ok("strength -> " + ", ".join(f"{r['strengthBodyRegion']}={r['score']}" for r in sc))

        print("3. Refresh-token grant (no password)")
        if not c.refresh_token:
            print("  SKIP  no refresh token returned"); return
        old = c.refresh_token
        c2 = TonalClient(s, email, password=None, refresh_token=old)  # no password: must use refresh
        u2 = await c2.userinfo(); ok(f"refreshed token works (user {u2['id'][:8]}…); refresh token {'rotated' if c2.refresh_token != old else 'unchanged'}")
    print("\nAll checks passed.")


asyncio.run(main())
