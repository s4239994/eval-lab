"""Seed bank for synthetic inputs.

The app under test is "Stacktrace Sherpa": paste an error message, get an
explanation and a fix. Following Hamel Husain's advice we don't just ask an LLM
for "100 test cases" - we define dimensions (persona x scenario x difficulty)
and build one input per tuple.

Every snippet carries a ground-truth `root_cause` (what a good answer must get
at) and `key_terms` (any one of them showing up is evidence the answer found
the root cause). Those power the reference-based code assertion and the
reference-guided judge prompt.
"""

from __future__ import annotations

PERSONAS: dict[str, str] = {
    "student": "First-year CS student, nervous, little jargon",
    "switcher": "Bootcamp career switcher, knows the basics, wants the why",
    "senior": "Senior backend engineer in a hurry, wants the fix in one line",
    "datasci": "Data scientist living in notebooks, shaky on tooling",
}

SCENARIOS: dict[str, str] = {
    "python": "Python runtime error",
    "javascript": "JavaScript / React / Node error",
    "git": "git command failure",
    "sql": "SQL / database error",
    "docker": "Docker / containers",
    "packaging": "pip / npm install failure",
}

DIFFICULTIES: dict[str, str] = {
    "clean": "Short, single obvious error",
    "noisy": "Long log, the real error is buried",
    "misleading": "Surface message points the wrong way, root cause is elsewhere",
}

# Persona message templates. {context} = what they were doing, {error} = pasted text.
PERSONA_TEMPLATES: dict[str, list[str]] = {
    "student": [
        "hi!! sorry if this is a dumb question but i'm {context} and i got this and i have no idea what it means :(\n\n{error}",
        "my assignment is due tonight and i keep getting this error. i was {context}. what did i do wrong??\n\n{error}",
        "ok so I'm really new to this. I was {context} and now this shows up:\n\n{error}\n\ncan you explain it like i'm 5",
    ],
    "switcher": [
        "I'm {context} and hit this. I'd like to understand why it happens, not just copy a fix.\n\n{error}",
        "Getting this while {context}. I've googled a bit but the answers contradict each other.\n\n{error}",
        "Context: {context}. Here's the error:\n\n{error}\n\nWhat's actually going on here?",
    ],
    "senior": [
        "{error}\n\n({context}) - fix?",
        "quick one, {context}:\n\n{error}",
        "{context}. tl;dr please.\n\n{error}",
    ],
    "datasci": [
        "I'm {context} and this popped up. I mostly do pandas/sklearn so tooling stuff confuses me.\n\n{error}",
        "Not a software engineer, just {context}. What does this mean?\n\n{error}",
        "Was {context} and got this. Is it my code or my setup?\n\n{error}",
    ],
}

# (scenario, difficulty) -> two snippets each
SNIPPETS: list[dict] = [
    # ---------------------------------------------------------------- python
    {
        "id": "py-concat", "scenario": "python", "difficulty": "clean",
        "context": "printing a student's average grade",
        "error": 'Traceback (most recent call last):\n  File "grades.py", line 12, in <module>\n    print("Your average is " + avg)\nTypeError: can only concatenate str (not "float") to str',
        "error_token": "TypeError",
        "root_cause": "avg is a float; convert with str(avg) or use an f-string.",
        "key_terms": ["str(avg", "str(", "f-string", 'f"', "f'", ".format", "format("],
    },
    {
        "id": "py-keyerror", "scenario": "python", "difficulty": "clean",
        "context": "looking up a user's email in a dict",
        "error": 'Traceback (most recent call last):\n  File "app.py", line 31, in <module>\n    send_welcome(get_user(7))\n  File "app.py", line 27, in get_user\n    return users[user_id]["email"]\nKeyError: \'email\'',
        "error_token": "KeyError",
        "root_cause": "The user record for id 7 has no 'email' key; guard with .get() or check the data.",
        "key_terms": [".get(", "if 'email' in", 'if "email" in', "in users[", "setdefault", "doesn't have an", "does not have an", "missing"],
    },
    {
        "id": "py-pandas-space", "scenario": "python", "difficulty": "noisy",
        "context": "summing revenue per region from a CSV export",
        "error": (
            ">>> df = pd.read_csv('sales_q3.csv')\n>>> print(df.columns)\n"
            "Index(['date', ' Revenue', 'region'], dtype='object')\n"
            ">>> df.groupby('region')['Revenue'].sum()\n"
            "Traceback (most recent call last):\n"
            '  File "/opt/conda/lib/python3.11/site-packages/pandas/core/indexes/base.py", line 3790, in get_loc\n'
            "    return self._engine.get_loc(casted_key)\n"
            '  File "index.pyx", line 152, in pandas._libs.index.IndexEngine.get_loc\n'
            '  File "index.pyx", line 181, in pandas._libs.index.IndexEngine.get_loc\n'
            '  File "pandas/_libs/hashtable_class_helper.pxi", line 7080, in pandas._libs.hashtable.PyObjectHashTable.get_item\n'
            '  File "pandas/_libs/hashtable_class_helper.pxi", line 7088, in pandas._libs.hashtable.PyObjectHashTable.get_item\n'
            "KeyError: 'Revenue'\n\n"
            "The above exception was the direct cause of the following exception:\n\n"
            "Traceback (most recent call last):\n"
            '  File "<stdin>", line 1, in <module>\n'
            '  File "/opt/conda/lib/python3.11/site-packages/pandas/core/groupby/generic.py", line 1951, in __getitem__\n'
            "    return super().__getitem__(key)\n"
            '  File "/opt/conda/lib/python3.11/site-packages/pandas/core/base.py", line 244, in __getitem__\n'
            '    raise KeyError(f"Column not found: {key}")\n'
            "KeyError: 'Column not found: Revenue'"
        ),
        "error_token": "KeyError",
        "root_cause": "The CSV header has a leading space: the column is ' Revenue'. Strip column names (df.columns.str.strip()).",
        "key_terms": ["space", "whitespace", "strip", "' Revenue'", "skipinitialspace"],
    },
    {
        "id": "py-django-migrate", "scenario": "python", "difficulty": "noisy",
        "context": "opening my Django blog's homepage for the first time",
        "error": (
            "Internal Server Error: /\n"
            "Traceback (most recent call last):\n"
            '  File "/home/me/blog/.venv/lib/python3.12/site-packages/django/db/backends/utils.py", line 105, in _execute\n'
            "    return self.cursor.execute(sql, params)\n"
            '  File "/home/me/blog/.venv/lib/python3.12/site-packages/django/db/backends/sqlite3/base.py", line 329, in execute\n'
            "    return super().execute(query, params)\n"
            "sqlite3.OperationalError: no such table: blog_post\n\n"
            "The above exception was the direct cause of the following exception:\n\n"
            "Traceback (most recent call last):\n"
            '  File "/home/me/blog/.venv/lib/python3.12/site-packages/django/core/handlers/exception.py", line 55, in inner\n'
            "    response = get_response(request)\n"
            '  File "/home/me/blog/.venv/lib/python3.12/site-packages/django/core/handlers/base.py", line 197, in _get_response\n'
            "    response = wrapped_callback(request, *callback_args, **callback_kwargs)\n"
            '  File "/home/me/blog/blog/views.py", line 9, in index\n'
            "    return render(request, 'blog/index.html', {'posts': posts})\n"
            '  File "/home/me/blog/.venv/lib/python3.12/site-packages/django/template/defaulttags.py", line 194, in render\n'
            "    len_values = len(values)\n"
            '  File "/home/me/blog/.venv/lib/python3.12/site-packages/django/db/models/query.py", line 380, in __len__\n'
            "    self._fetch_all()\n"
            "django.db.utils.OperationalError: no such table: blog_post\n"
            '[14/Dec/2026 10:02:11] "GET / HTTP/1.1" 500 145233\n'
            '[14/Dec/2026 10:02:11] "GET /favicon.ico HTTP/1.1" 404 2110'
        ),
        "error_token": "OperationalError",
        "root_cause": "Migrations were never applied: run makemigrations blog then migrate.",
        "key_terms": ["migrate", "migration"],
    },
    {
        "id": "py-wrong-pip", "scenario": "python", "difficulty": "misleading",
        "context": "running my scraper right after installing requests",
        "error": (
            "$ pip install requests\n"
            "Requirement already satisfied: requests in ./.venv/lib/python3.12/site-packages (2.32.3)\n"
            "$ python3 scrape.py\n"
            "Traceback (most recent call last):\n"
            '  File "/home/me/scrape.py", line 1, in <module>\n'
            "    import requests\n"
            "ModuleNotFoundError: No module named 'requests'\n"
            "$ which python3\n/usr/bin/python3"
        ),
        "error_token": "ModuleNotFoundError",
        "root_cause": "pip belongs to the .venv but python3 is the system interpreter. Activate the venv or use python -m pip / .venv/bin/python.",
        "key_terms": ["activate", "python -m pip", "python3 -m pip", ".venv/bin/python", "different python", "different interpreter", "system python", "/usr/bin/python3"],
    },
    {
        "id": "py-property-recursion", "scenario": "python", "difficulty": "misleading",
        "context": "adding a balance property to my Account class",
        "error": (
            "Traceback (most recent call last):\n"
            '  File "bank.py", line 20, in <module>\n'
            "    print(acct.balance)\n"
            '  File "bank.py", line 9, in balance\n'
            "    return self.balance\n"
            '  File "bank.py", line 9, in balance\n'
            "    return self.balance\n"
            '  File "bank.py", line 9, in balance\n'
            "    return self.balance\n"
            "  [Previous line repeated 996 more times]\n"
            "RecursionError: maximum recursion depth exceeded"
        ),
        "error_token": "RecursionError",
        "root_cause": "The balance property returns self.balance, which calls itself. Store the value in self._balance. Raising the recursion limit is wrong.",
        "key_terms": ["_balance", "self._", "calls itself", "itself"],
    },
    # ------------------------------------------------------------ javascript
    {
        "id": "js-map-undefined", "scenario": "javascript", "difficulty": "clean",
        "context": "rendering a todo list from an API in React",
        "error": "Uncaught TypeError: Cannot read properties of undefined (reading 'map')\n    at TodoList (TodoList.jsx:14:20)\n    at renderWithHooks (react-dom.development.js:16305:18)",
        "error_token": "TypeError",
        "root_cause": "todos is undefined on first render before the fetch resolves; initialise state to [] or guard with ?. / &&.",
        "key_terms": ["useState([])", "?.", "optional chaining", "empty array", "initial state", "initialize", "initialise", "&&", "default"],
    },
    {
        "id": "js-not-defined", "scenario": "javascript", "difficulty": "clean",
        "context": "calling a helper from another file",
        "error": "Uncaught ReferenceError: fetchUser is not defined\n    at loadProfile (app.js:33:5)\n    at HTMLButtonElement.<anonymous> (app.js:51:3)",
        "error_token": "ReferenceError",
        "root_cause": "fetchUser lives in another module and was never imported/exported (or the script isn't loaded).",
        "key_terms": ["import", "export", "script tag", "<script"],
    },
    {
        "id": "js-hydration", "scenario": "javascript", "difficulty": "noisy",
        "context": "adding a 'last updated' clock to my Next.js navbar",
        "error": (
            "  ▲ Next.js 14.2.3\n  - Local: http://localhost:3000\n\n ✓ Ready in 2.1s\n ○ Compiling / ...\n ✓ Compiled / in 3.4s (812 modules)\n"
            " ⚠ ./app/layout.tsx\n   Warning: viewport meta tag is deprecated in metadata export\n"
            " ⚠ Fast Refresh had to perform a full reload.\n"
            "Warning: Text content did not match. Server: \"10:42:01 AM\" Client: \"10:42:03 AM\"\n"
            "    at span\n    at Clock (webpack-internal:///./components/Clock.tsx:12:9)\n    at nav\n    at Navbar\n"
            "Unhandled Runtime Error\n"
            "Error: Hydration failed because the initial UI does not match what was rendered on the server.\n"
            "See more info here: https://nextjs.org/docs/messages/react-hydration-error\n"
            " GET / 200 in 3711ms\n GET /_next/static/webpack/b6a7.webpack.hot-update.json 404 in 12ms"
        ),
        "error_token": "hydration",
        "root_cause": "Clock renders new Date() on the server and again on the client, so the text differs. Render the time only on the client (useEffect / dynamic with ssr:false / suppressHydrationWarning).",
        "key_terms": ["useEffect", "suppressHydrationWarning", "ssr: false", "ssr:false", "only on the client", "client-side only", "after mount", "mounted"],
    },
    {
        "id": "js-jest-fetch", "scenario": "javascript", "difficulty": "noisy",
        "context": "running the test suite in CI",
        "error": (
            "> jest --ci\n\n"
            " PASS  src/utils/format.test.ts\n PASS  src/utils/date.test.ts\n PASS  src/components/Button.test.tsx\n"
            " PASS  src/components/Modal.test.tsx\n PASS  src/hooks/useToggle.test.ts\n PASS  src/store/cart.test.ts\n"
            " FAIL  src/api/client.test.ts\n  ● getProducts › returns the product list\n\n"
            "    ReferenceError: fetch is not defined\n\n"
            "      12 | export async function getProducts() {\n    > 13 |   const res = await fetch(`${BASE}/products`);\n         |               ^\n"
            "      at getProducts (src/api/client.ts:13:15)\n\n"
            "Test Suites: 1 failed, 6 passed, 7 total\nTests:       1 failed, 41 passed, 42 total\n"
            "Time:        6.211 s\n\n$ node --version\nv16.20.2"
        ),
        "error_token": "fetch",
        "root_cause": "Node 16 has no global fetch. Upgrade to Node 18+ or polyfill/mock fetch in the Jest setup.",
        "key_terms": ["node 18", "node 20", "node 22", "upgrade node", "polyfill", "node-fetch", "whatwg-fetch", "mock fetch", "jest.fn", "global.fetch"],
    },
    {
        "id": "js-cors-500", "scenario": "javascript", "difficulty": "misleading",
        "context": "submitting the login form of my React app to my Express API",
        "error": (
            "Access to fetch at 'http://localhost:8000/api/login' from origin 'http://localhost:5173' has been blocked by CORS policy: "
            "No 'Access-Control-Allow-Origin' header is present on the requested resource.\n"
            "POST http://localhost:8000/api/login net::ERR_FAILED 500 (Internal Server Error)\n"
            "(other endpoints like GET /api/products work fine from the same app)"
        ),
        "error_token": "CORS",
        "root_cause": "CORS is configured (other routes work); the login handler is crashing with a 500 and the error response lacks CORS headers. Check the server logs.",
        "key_terms": ["500", "server log", "server error", "backend log", "crash", "internal server error"],
    },
    {
        "id": "js-unexpected-token", "scenario": "javascript", "difficulty": "misleading",
        "context": "loading products from /api/products in my Vite app",
        "error": "Uncaught (in promise) SyntaxError: Unexpected token '<', \"<!DOCTYPE \"... is not valid JSON\n    at async loadProducts (products.js:4:16)",
        "error_token": "SyntaxError",
        "root_cause": "The response is an HTML page (404 / dev-server index.html fallback), not JSON. The URL or proxy is wrong; inspect the response body.",
        "key_terms": ["html", "404", "wrong url", "proxy", "endpoint", "response.text", "network tab", "index.html"],
    },
    # ------------------------------------------------------------------ git
    {
        "id": "git-push-rejected", "scenario": "git", "difficulty": "clean",
        "context": "pushing my changes to main",
        "error": "To github.com:team/site.git\n ! [rejected]        main -> main (fetch first)\nerror: failed to push some refs to 'github.com:team/site.git'\nhint: Updates were rejected because the remote contains work that you do not\nhint: have locally.",
        "error_token": "rejected",
        "root_cause": "Someone pushed first. git pull (--rebase) then push. Not --force.",
        "key_terms": ["git pull", "pull --rebase", "git fetch"],
    },
    {
        "id": "git-checkout-dirty", "scenario": "git", "difficulty": "clean",
        "context": "switching to my teammate's branch",
        "error": "error: Your local changes to the following files would be overwritten by checkout:\n\tsrc/config.js\nPlease commit your changes or stash them before you switch branches.\nAborting",
        "error_token": "local changes",
        "root_cause": "Uncommitted edits to src/config.js conflict with the target branch; commit or git stash first.",
        "key_terms": ["stash", "commit"],
    },
    {
        "id": "git-rebase-conflict", "scenario": "git", "difficulty": "noisy",
        "context": "rebasing my feature branch onto main",
        "error": (
            "$ git rebase main\n"
            "Auto-merging src/api/auth.ts\nAuto-merging src/api/users.ts\nAuto-merging src/components/Header.tsx\n"
            "Auto-merging README.md\nAuto-merging package.json\nAuto-merging package-lock.json\n"
            "CONFLICT (content): Merge conflict in package-lock.json\n"
            "error: could not apply 3f2a1c9... add auth middleware\n"
            "hint: Resolve all conflicts manually, mark them as resolved with\n"
            "hint: \"git add/rm <conflicted_files>\", then run \"git rebase --continue\".\n"
            "hint: You can instead skip this commit: run \"git rebase --skip\".\n"
            "hint: To abort and get back to the state before \"git rebase\", run \"git rebase --abort\".\n"
            "Could not apply 3f2a1c9... add auth middleware"
        ),
        "error_token": "conflict",
        "root_cause": "Only package-lock.json conflicts. Regenerate it (take main's version + npm install), git add it, git rebase --continue.",
        "key_terms": ["rebase --continue", "npm install", "regenerate", "git add package-lock"],
    },
    {
        "id": "git-large-file", "scenario": "git", "difficulty": "noisy",
        "context": "pushing after I deleted the model file in a new commit",
        "error": (
            "Enumerating objects: 23, done.\nCounting objects: 100% (23/23), done.\nDelta compression using up to 10 threads\n"
            "Compressing objects: 100% (15/15), done.\nWriting objects: 100% (17/17), 231.40 MiB | 9.80 MiB/s, done.\n"
            "Total 17 (delta 5), reused 0 (delta 0), pack-reused 0\n"
            "remote: Resolving deltas: 100% (5/5), completed with 4 local objects.\n"
            "remote: error: Trace: 8f1c7c0e2a2b\n"
            "remote: error: See https://gh.io/lfs for more information.\n"
            "remote: error: File data/model.bin is 245.32 MB; this exceeds GitHub's file size limit of 100.00 MB\n"
            "remote: error: GH001: Large files detected. You may want to try Git Large File Storage - https://git-lfs.github.com.\n"
            "To github.com:me/classifier.git\n ! [remote rejected] main -> main (pre-receive hook declined)\n"
            "error: failed to push some refs to 'github.com:me/classifier.git'"
        ),
        "error_token": "limit",
        "root_cause": "The file is still in an earlier commit; deleting it later doesn't help. Rewrite history (git rm --cached + amend/rebase, git filter-repo, BFG) or use LFS.",
        "key_terms": ["history", "filter-repo", "filter-branch", "bfg", "rebase -i", "amend", "earlier commit", "previous commit"],
    },
    {
        "id": "git-zip-download", "scenario": "git", "difficulty": "misleading",
        "context": "trying to commit to the project I downloaded from GitHub",
        "error": "me@laptop ~/Downloads/project-main $ git status\nfatal: not a git repository (or any of the parent directories): .git",
        "error_token": "not a git repository",
        "root_cause": "The folder is a ZIP download (project-main), which has no .git. Clone the repo instead (or git init + add remote).",
        "key_terms": ["clone", "zip", "downloaded"],
    },
    {
        "id": "git-password-auth", "scenario": "git", "difficulty": "misleading",
        "context": "pushing to GitHub over https, and I'm sure my password is right",
        "error": "remote: Support for password authentication was removed on August 13, 2021.\nremote: Please see https://docs.github.com/get-started/getting-started-with-git/about-remote-repositories#cloning-with-https-urls for information on currently recommended modes of authentication.\nfatal: Authentication failed for 'https://github.com/me/notes.git/'",
        "error_token": "Authentication failed",
        "root_cause": "GitHub no longer accepts account passwords over HTTPS; use a personal access token, SSH key, or gh auth login.",
        "key_terms": ["token", "ssh", "gh auth"],
    },
    # ------------------------------------------------------------------ sql
    {
        "id": "sql-double-quotes", "scenario": "sql", "difficulty": "clean",
        "context": "filtering users by name in Postgres",
        "error": 'ERROR:  column "username" does not exist\nLINE 1: SELECT * FROM users WHERE name = "username";\n                                         ^',
        "error_token": "does not exist",
        "root_cause": "Double quotes mean identifiers in Postgres; string literals need single quotes: name = 'username'.",
        "key_terms": ["single quote", "'username'", "double quote", "identifier"],
    },
    {
        "id": "sql-duplicate", "scenario": "sql", "difficulty": "clean",
        "context": "seeding test users in MySQL",
        "error": "ERROR 1062 (23000): Duplicate entry 'ana@example.com' for key 'users.email'",
        "error_token": "duplicate",
        "root_cause": "users.email is UNIQUE and that email already exists; skip it, use INSERT IGNORE / ON DUPLICATE KEY UPDATE, or clear the table first.",
        "key_terms": ["unique", "already exists", "on duplicate", "insert ignore", "upsert", "already in"],
    },
    {
        "id": "sql-quoted-table", "scenario": "sql", "difficulty": "noisy",
        "context": "running the nightly report script against Postgres",
        "error": (
            "2026-12-14 02:00:01 INFO  report: starting nightly run\n"
            "2026-12-14 02:00:01 INFO  sqlalchemy.engine.Engine select pg_catalog.version()\n"
            "2026-12-14 02:00:01 INFO  sqlalchemy.engine.Engine [raw sql] {}\n"
            "2026-12-14 02:00:01 INFO  sqlalchemy.engine.Engine select current_schema()\n"
            "2026-12-14 02:00:01 INFO  sqlalchemy.engine.Engine BEGIN (implicit)\n"
            "2026-12-14 02:00:01 INFO  sqlalchemy.engine.Engine SELECT * FROM Orders WHERE created_at > now() - interval '1 day'\n"
            "2026-12-14 02:00:01 INFO  sqlalchemy.engine.Engine [generated in 0.00021s] {}\n"
            "2026-12-14 02:00:01 INFO  sqlalchemy.engine.Engine ROLLBACK\n"
            "Traceback (most recent call last):\n"
            '  File "/srv/report/.venv/lib/python3.12/site-packages/sqlalchemy/engine/base.py", line 1967, in _exec_single_context\n'
            "    self.dialect.do_execute(\n"
            "psycopg2.errors.UndefinedTable: relation \"orders\" does not exist\n"
            "LINE 1: SELECT * FROM Orders WHERE created_at > now() - interval '1 ...\n\n"
            "-- for reference, migrations/001_init.sql contains:\n"
            "-- CREATE TABLE \"Orders\" (id serial primary key, created_at timestamptz, total numeric);"
        ),
        "error_token": "UndefinedTable",
        "root_cause": 'The table was created quoted as "Orders" (case-sensitive); unquoted Orders folds to orders. Quote it in the query or rename the table to lowercase.',
        "key_terms": ["case", "lowercase", "lower case", "quoted", '"orders"'],
    },
    {
        "id": "sql-fk-skipped", "scenario": "sql", "difficulty": "noisy",
        "context": "importing customers and orders from CSV into SQLite",
        "error": (
            "import: customers.csv -> 1,204 rows\n"
            "WARN  import: skipped 3 customer rows (missing email): ids 1042, 1077, 1190\n"
            "import: orders.csv\n"
            "INSERT INTO orders (id, customer_id, total) VALUES (1, 1001, 19.99)\n"
            "INSERT INTO orders (id, customer_id, total) VALUES (2, 1003, 5.50)\n"
            "INSERT INTO orders (id, customer_id, total) VALUES (3, 1010, 42.00)\n"
            "INSERT INTO orders (id, customer_id, total) VALUES (4, 1021, 7.25)\n"
            "INSERT INTO orders (id, customer_id, total) VALUES (5, 1042, 88.10)\n"
            "Traceback (most recent call last):\n"
            '  File "import.py", line 58, in <module>\n'
            "    cur.execute(sql, row)\n"
            "sqlite3.IntegrityError: FOREIGN KEY constraint failed"
        ),
        "error_token": "IntegrityError",
        "root_cause": "Order 5 references customer 1042, which the importer skipped earlier for a missing email. Fix/import that customer or skip orphan orders.",
        "key_terms": ["1042", "skipped", "orphan"],
    },
    {
        "id": "sql-reserved-user", "scenario": "sql", "difficulty": "misleading",
        "context": "listing active accounts; the syntax looks fine to me",
        "error": 'ERROR:  syntax error at or near "user"\nLINE 1: SELECT id, email FROM user WHERE active = true;\n                              ^',
        "error_token": "syntax error",
        "root_cause": 'user is a reserved word in Postgres; quote it ("user") or rename the table (users).',
        "key_terms": ["reserved", "keyword", '"user"', "rename"],
    },
    {
        "id": "sql-group-by", "scenario": "sql", "difficulty": "misleading",
        "context": "moving a query from MySQL to Postgres, it worked fine in MySQL",
        "error": 'ERROR:  column "orders.created_at" must appear in the GROUP BY clause or be used in an aggregate function\nLINE 1: SELECT customer_id, created_at, COUNT(*) FROM orders GROUP BY customer_id;\n                            ^',
        "error_token": "GROUP BY",
        "root_cause": "Each customer has many created_at values; pick one with an aggregate (MAX/MIN) or drop the column. MySQL only allowed it with ONLY_FULL_GROUP_BY off.",
        "key_terms": ["max(", "min(", "aggregate", "only_full_group_by", "remove created_at", "drop created_at"],
    },
    # --------------------------------------------------------------- docker
    {
        "id": "docker-port", "scenario": "docker", "difficulty": "clean",
        "context": "starting a postgres container",
        "error": "docker: Error response from daemon: driver failed programming external connectivity on endpoint pg (4f1e...): Bind for 0.0.0.0:5432 failed: port is already allocated.",
        "error_token": "5432",
        "root_cause": "Something (often a local Postgres or another container) already uses 5432; stop it or map another host port (-p 5433:5432).",
        "key_terms": ["docker ps", "5433", "different port", "another port", "local postgres", "lsof", "netstat", "stop"],
    },
    {
        "id": "docker-daemon", "scenario": "docker", "difficulty": "clean",
        "context": "running docker compose up",
        "error": "Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?",
        "error_token": "daemon",
        "root_cause": "The Docker engine isn't running; start Docker Desktop or systemctl start docker (or add yourself to the docker group).",
        "key_terms": ["docker desktop", "systemctl", "start docker", "service docker", "docker group"],
    },
    {
        "id": "docker-npm-ci", "scenario": "docker", "difficulty": "noisy",
        "context": "building the image for my Node API",
        "error": (
            "[+] Building 14.2s (9/11)\n"
            " => [internal] load build definition from Dockerfile                    0.0s\n"
            " => [internal] load metadata for docker.io/library/node:20-alpine       1.1s\n"
            " => [internal] load .dockerignore                                       0.0s\n"
            " => [1/7] FROM docker.io/library/node:20-alpine@sha256:7e2...           3.9s\n"
            " => [internal] load build context                                       0.4s\n"
            " => [2/7] WORKDIR /app                                                  0.1s\n"
            " => [3/7] RUN apk add --no-cache tini                                   2.0s\n"
            " => [4/7] COPY package.json ./                                          0.0s\n"
            " => ERROR [5/7] RUN npm ci --omit=dev                                   6.6s\n"
            "------\n > [5/7] RUN npm ci --omit=dev:\n"
            "6.401 npm ERR! code EUSAGE\n"
            "6.402 npm ERR! The `npm ci` command can only install with an existing package-lock.json or\n"
            "6.402 npm ERR! npm-shrinkwrap.json with lockfileVersion >= 1.\n"
            "------\nERROR: failed to solve: process \"/bin/sh -c npm ci --omit=dev\" did not complete successfully: exit code: 1"
        ),
        "error_token": "npm ci",
        "root_cause": "The Dockerfile copies only package.json; npm ci needs package-lock.json too. COPY package*.json ./ (and make sure .dockerignore doesn't exclude it).",
        "key_terms": ["package*.json", "package-lock.json ./", "copy package-lock", "copy the lock", "only copies", "copies only", "only package.json", "package-lock.json into"],
    },
    {
        "id": "docker-compose-localhost", "scenario": "docker", "difficulty": "noisy",
        "context": "bringing up my Django app and Postgres with docker compose",
        "error": (
            "db-1   | PostgreSQL init process complete; ready for start up.\n"
            "db-1   | 2026-12-14 09:12:03.101 UTC [1] LOG:  starting PostgreSQL 16.4 on x86_64-pc-linux-musl\n"
            "db-1   | 2026-12-14 09:12:03.102 UTC [1] LOG:  listening on IPv4 address \"0.0.0.0\", port 5432\n"
            "db-1   | 2026-12-14 09:12:03.110 UTC [1] LOG:  database system is ready to accept connections\n"
            "web-1  | Watching for file changes with StatReloader\n"
            "web-1  | Performing system checks...\n"
            "web-1  | django.db.utils.OperationalError: connection to server at \"localhost\" (127.0.0.1), port 5432 failed: Connection refused\n"
            "web-1  | \tIs the server running on that host and accepting TCP/IP connections?\n"
            "web-1  | connection to server at \"localhost\" (::1), port 5432 failed: Cannot assign requested address\n"
            "web-1 exited with code 1\n"
            "# settings.py: DATABASES['default']['HOST'] = 'localhost'"
        ),
        "error_token": "OperationalError",
        "root_cause": "Inside the web container, localhost is the container itself. Use the compose service name: HOST = 'db'. (The db is already ready, so depends_on/waiting is not the issue.)",
        "key_terms": ["service name", "'db'", '"db"', "host=db", "db_host=db", "host: db", "to db"],
    },
    {
        "id": "docker-crlf", "scenario": "docker", "difficulty": "misleading",
        "context": "running my container built on Windows; the file is definitely in the image",
        "error": "$ docker run myapp\nexec /usr/local/bin/docker-entrypoint.sh: no such file or directory\n$ docker run --entrypoint ls myapp -l /usr/local/bin/docker-entrypoint.sh\n-rwxr-xr-x 1 root root 412 Dec 14 09:30 /usr/local/bin/docker-entrypoint.sh",
        "error_token": "no such file or directory",
        "root_cause": "The script exists; the shebang line ends in CRLF (#!/bin/sh\\r) from Windows, so the interpreter isn't found. Convert to LF (dos2unix, .gitattributes).",
        "key_terms": ["crlf", "line ending", "dos2unix", "\\r", "lf "],
    },
    {
        "id": "docker-exec-format", "scenario": "docker", "difficulty": "misleading",
        "context": "deploying an image I built on my M2 MacBook to our Linux server",
        "error": "standard_init_linux.go:228: exec user process caused: exec format error",
        "error_token": "exec format error",
        "root_cause": "Image was built for arm64 (Apple Silicon) and the server is amd64. Build with --platform linux/amd64 (buildx).",
        "key_terms": ["architecture", "arm64", "amd64", "--platform", "buildx", "apple silicon"],
    },
    # ------------------------------------------------------------ packaging
    {
        "id": "pkg-eresolve", "scenario": "packaging", "difficulty": "clean",
        "context": "installing react-beautiful-dnd in my React 18 app",
        "error": "npm ERR! code ERESOLVE\nnpm ERR! ERESOLVE unable to resolve dependency tree\nnpm ERR!\nnpm ERR! While resolving: kanban@0.1.0\nnpm ERR! Found: react@18.2.0\nnpm ERR! node_modules/react\nnpm ERR!   react@\"^18.2.0\" from the root project\nnpm ERR!\nnpm ERR! Could not resolve dependency:\nnpm ERR! peer react@\"^16.8.5 || ^17.0.0\" from react-beautiful-dnd@13.1.1",
        "error_token": "ERESOLVE",
        "root_cause": "react-beautiful-dnd only declares peer support up to React 17. Use a maintained fork (@hello-pangea/dnd) or --legacy-peer-deps knowingly.",
        "key_terms": ["peer", "legacy-peer-deps", "hello-pangea", "react 17", "fork", "alternative"],
    },
    {
        "id": "pkg-externally-managed", "scenario": "packaging", "difficulty": "clean",
        "context": "running pip install numpy on Ubuntu 24.04",
        "error": "error: externally-managed-environment\n\n× This environment is externally managed\n╰─> To install Python packages system-wide, try apt install\n    python3-xyz, where xyz is the package you are trying to\n    install.\n\n    If you wish to install a non-Debian-packaged Python package,\n    create a virtual environment using python3 -m venv path/to/venv.",
        "error_token": "externally-managed-environment",
        "root_cause": "Ubuntu protects the system Python (PEP 668). Create a venv (or use pipx/apt). Avoid --break-system-packages.",
        "key_terms": ["venv", "virtual environment", "pipx"],
    },
    {
        "id": "pkg-pg-config", "scenario": "packaging", "difficulty": "noisy",
        "context": "pip installing requirements.txt in a fresh python:3.12-slim container",
        "error": (
            "Collecting psycopg2==2.9.9 (from -r requirements.txt (line 4))\n"
            "  Downloading psycopg2-2.9.9.tar.gz (384 kB)\n"
            "     ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 384.9/384.9 kB 6.1 MB/s eta 0:00:00\n"
            "  Preparing metadata (setup.py) ... error\n"
            "  error: subprocess-exited-with-error\n\n"
            "  × python setup.py egg_info did not run successfully.\n"
            "  │ exit code: 1\n"
            "  ╰─> [23 lines of output]\n"
            "      running egg_info\n      creating /tmp/pip-pip-egg-info-k2j1/psycopg2.egg-info\n"
            "      writing /tmp/pip-pip-egg-info-k2j1/psycopg2.egg-info/PKG-INFO\n"
            "      writing dependency_links to /tmp/pip-pip-egg-info-k2j1/psycopg2.egg-info/dependency_links.txt\n\n"
            "      Error: pg_config executable not found.\n\n"
            "      pg_config is required to build psycopg2 from source.  Please add the directory\n"
            "      containing pg_config to the $PATH or specify the full executable path with the\n"
            "      option:\n\n          python setup.py build_ext --pg-config /path/to/pg_config build ...\n\n"
            "      If you prefer to avoid building psycopg2 from source, please install the PyPI\n"
            "      'psycopg2-binary' package instead.\n"
            "      [end of output]\n\n"
            "note: This error originates from a subprocess, and is likely not a problem with pip.\n"
            "error: metadata-generation-failed"
        ),
        "error_token": "pg_config",
        "root_cause": "psycopg2 builds from source and needs libpq-dev (+ gcc) in the slim image; or switch to psycopg2-binary.",
        "key_terms": ["psycopg2-binary", "libpq-dev", "libpq", "postgresql-dev", "apt-get install"],
    },
    {
        "id": "pkg-node-sass", "scenario": "packaging", "difficulty": "noisy",
        "context": "running npm install on an old project I cloned",
        "error": (
            "npm WARN deprecated request@2.88.2: request has been deprecated, see https://github.com/request/request/issues/3142\n"
            "npm WARN deprecated har-validator@5.1.5: this library is no longer supported\n"
            "npm WARN deprecated uuid@3.4.0: Please upgrade  to version 7 or higher.\n"
            "npm WARN deprecated tar@2.2.2: This version of tar is no longer supported\n"
            "npm WARN deprecated core-js@2.6.12: core-js@<3.23.3 is no longer maintained\n"
            "npm WARN deprecated node-sass@4.14.1: Node Sass is no longer supported. Please use `sass` instead.\n"
            "npm ERR! code 1\nnpm ERR! path /home/me/old-site/node_modules/node-sass\n"
            "npm ERR! command failed\nnpm ERR! command sh -c node scripts/build.js\n"
            "npm ERR! gyp info it worked if it ends with ok\n"
            "npm ERR! gyp verb cli [ '/usr/bin/node', '/home/me/old-site/node_modules/node-gyp/bin/node-gyp.js', 'rebuild' ]\n"
            "npm ERR! gyp verb check python checking for Python executable \"python2\" in the PATH\n"
            "npm ERR! gyp ERR! stack Error: Could not find any Python installation to use\n"
            "npm ERR! gyp ERR! node -v v20.11.0\n"
            "npm ERR! Build failed with error code: 1"
        ),
        "error_token": "node-sass",
        "root_cause": "node-sass 4.x can't build on Node 20 (needs python2 + old node). Replace node-sass with the `sass` package; the deprecation warnings are noise.",
        "key_terms": ["npm install sass", "dart-sass", "replace node-sass", "switch to sass", "`sass`", "uninstall node-sass", "'sass'", '"sass"'],
    },
    {
        "id": "pkg-markupsafe", "scenario": "packaging", "difficulty": "misleading",
        "context": "starting an old Flask app; I didn't change any code",
        "error": "Traceback (most recent call last):\n  File \"app.py\", line 1, in <module>\n    from flask import Flask\n  File \".venv/lib/python3.10/site-packages/flask/__init__.py\", line 14, in <module>\n    from jinja2 import escape\n  File \".venv/lib/python3.10/site-packages/jinja2/__init__.py\", line 12, in <module>\n    from .environment import Environment\n  File \".venv/lib/python3.10/site-packages/jinja2/filters.py\", line 13, in <module>\n    from markupsafe import soft_unicode\nImportError: cannot import name 'soft_unicode' from 'markupsafe'",
        "error_token": "ImportError",
        "root_cause": "A newer markupsafe (2.1+) removed soft_unicode, which this old Jinja2 still imports. Pin markupsafe==2.0.1 or upgrade Flask/Jinja2 together.",
        "key_terms": ["2.0.1", "upgrade flask", "upgrade jinja", "pin", "version", "incompatib"],
    },
    {
        "id": "pkg-eacces", "scenario": "packaging", "difficulty": "misleading",
        "context": "installing typescript globally",
        "error": "$ npm install -g typescript\nnpm ERR! code EACCES\nnpm ERR! syscall mkdir\nnpm ERR! path /usr/local/lib/node_modules/typescript\nnpm ERR! errno -13\nnpm ERR! Error: EACCES: permission denied, mkdir '/usr/local/lib/node_modules/typescript'",
        "error_token": "EACCES",
        "root_cause": "Global prefix is root-owned. Don't sudo npm; use nvm or set a user-level npm prefix (or npx / a local dev dependency).",
        "key_terms": ["nvm", "prefix", "npx", "save-dev", "-d typescript", "fnm", "volta"],
    },
]
