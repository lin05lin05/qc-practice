"""測試用的「迷你 Supabase」：把 supabase-js 的請求轉成本機 Postgres 查詢（含 RLS 權限）。
只實作本專案用到的部分：密碼登入、資料表查詢/新增/修改/刪除（eq 篩選、排序）、RPC。
登入後的 access_token 直接帶使用者 id，查詢時以 authenticated 角色 + test.uid 執行，等同 Supabase 的權限行為。
"""
import json
import re
import time
from urllib.parse import parse_qs, unquote, urlparse

import psycopg
from psycopg.types.json import Jsonb

IDENT = re.compile(r"^[a-z_][a-z0-9_]*$")


class MockBackend:
    def __init__(self, dsn):
        self.conn = psycopg.connect(dsn, autocommit=True)
        self.calls = []

    # ---------- helpers ----------
    def _as(self, uid):
        self.conn.execute("reset role")
        self.conn.execute("select set_config('test.uid', %s, false)", (uid or "",))
        self.conn.execute("set role authenticated" if uid else "set role anon")

    @staticmethod
    def _val(v):
        return Jsonb(v) if isinstance(v, (dict, list)) and not (isinstance(v, list) and all(isinstance(x, str) for x in v)) else v

    def _filters(self, qs):
        where, args = [], []
        for k, vals in qs.items():
            if k in ("select", "order", "limit", "offset", "columns", "on_conflict"):
                continue
            v = vals[0]
            if not IDENT.match(k):
                raise ValueError(f"bad column {k}")
            op, _, val = v.partition(".")
            if op == "eq":
                where.append(f'"{k}" = %s')
                args.append(unquote(val))
            elif op == "neq":
                where.append(f'"{k}" <> %s')
                args.append(unquote(val))
            elif op == "is" and val == "null":
                where.append(f'"{k}" is null')
            elif op == "not" and val == "is.null":
                where.append(f'"{k}" is not null')
            elif op == "in":
                items = [x.strip('"') for x in val.strip("()").split(",") if x]
                where.append(f'"{k}"::text = any(%s)')
                args.append(items)
            else:
                raise ValueError(f"unsupported filter {k}={v}")
        return (" where " + " and ".join(where)) if where else "", args

    @staticmethod
    def _select(qs):
        sel = qs.get("select", ["*"])[0]
        if sel == "*":
            return "*"
        cols = [c.strip() for c in sel.split(",")]
        assert all(IDENT.match(c) for c in cols), sel
        return ", ".join(f'"{c}"' for c in cols)

    @staticmethod
    def _order(qs):
        if "order" not in qs:
            return ""
        parts = []
        for p in qs["order"][0].split(","):
            col, *rest = p.split(".")
            assert IDENT.match(col)
            parts.append(f'"{col}" ' + ("desc" if "desc" in rest else "asc"))
        return " order by " + ", ".join(parts)

    def _rows(self, cur):
        if cur.description is None:
            return []
        names = [d.name for d in cur.description]
        return [dict(zip(names, [self._json(v) for v in r])) for r in cur.fetchall()]

    @staticmethod
    def _json(v):
        if hasattr(v, "isoformat"):
            return v.isoformat()
        if v.__class__.__name__ == "UUID":
            return str(v)
        if v.__class__.__name__ == "Decimal":  # numeric 欄位：PostgREST 回傳成數字
            return float(v)
        if isinstance(v, list):
            return [MockBackend._json(x) for x in v]
        if isinstance(v, dict):
            return {k: MockBackend._json(x) for k, x in v.items()}
        return v

    # ---------- main entry (Playwright route handler) ----------
    def handle(self, route):
        req = route.request
        u = urlparse(req.url)
        qs = parse_qs(u.query, keep_blank_values=True)
        auth = req.headers.get("authorization", "")
        uid = auth[len("Bearer uid:"):] if auth.startswith("Bearer uid:") else None
        path = u.path
        self.calls.append(f"{req.method} {path}")
        try:
            if path.startswith("/auth/v1/"):
                return self._auth(route, path[len("/auth/v1/"):], req, uid)
            if path.startswith("/rest/v1/rpc/"):
                return self._rpc(route, path[len("/rest/v1/rpc/"):], req, uid)
            if path.startswith("/rest/v1/"):
                return self._table(route, path[len("/rest/v1/"):], req, qs, uid)
            return route.fulfill(status=404, json={"message": "not found"})
        except psycopg.Error as e:
            self.conn.rollback() if not self.conn.autocommit else None
            msg = e.diag.message_primary or str(e)
            return route.fulfill(status=400, json={"code": e.sqlstate, "message": msg, "details": None, "hint": None})

    def _auth(self, route, sub, req, uid):
        if sub.startswith("token"):
            body = json.loads(req.post_data or "{}")
            self.conn.execute("reset role")
            row = self.conn.execute(
                "select id, email from auth.users where email = %s and encrypted_password = extensions.crypt(%s, encrypted_password) and email_confirmed_at is not null",
                (body.get("email"), body.get("password")),
            ).fetchone()
            if not row:
                return route.fulfill(status=400, json={"error": "invalid_grant", "error_description": "Invalid login credentials",
                                                        "msg": "Invalid login credentials", "code": "invalid_credentials"})
            user = {"id": str(row[0]), "aud": "authenticated", "role": "authenticated", "email": row[1]}
            return route.fulfill(json={"access_token": f"uid:{row[0]}", "refresh_token": f"r:{row[0]}", "token_type": "bearer",
                                       "expires_in": 3600, "expires_at": int(time.time()) + 3600, "user": user})
        if sub.startswith("logout"):
            return route.fulfill(status=204, body="")
        if sub.startswith("user"):
            return route.fulfill(json={"id": uid, "aud": "authenticated", "role": "authenticated"})
        return route.fulfill(json={})

    def _rpc(self, route, fn, req, uid):
        assert IDENT.match(fn)
        args = json.loads(req.post_data or "{}")
        self._as(uid)
        retset = self.conn.execute("select proretset from pg_proc where proname = %s", (fn,)).fetchone()
        named = ", ".join(f"{k} => %s" for k in args)
        vals = [self._val(v) for v in args.values()]
        if retset and retset[0]:
            rows = self._rows(self.conn.execute(f"select * from {fn}({named})", vals))
            return route.fulfill(json=rows)
        cur = self.conn.execute(f"select {fn}({named})", vals)
        val = cur.fetchone()[0]
        return route.fulfill(json=self._json(val))

    def _coltypes(self, table):
        self.conn.execute("reset role")
        return dict(self.conn.execute(
            "select column_name, data_type from information_schema.columns where table_schema = 'public' and table_name = %s", (table,)).fetchall())

    def _table(self, route, table, req, qs, uid):
        assert IDENT.match(table)
        types = self._coltypes(table)
        self._val = lambda v, _t=None: Jsonb(v) if isinstance(v, (dict, list)) and (types.get(_t) == "jsonb" if _t else not (isinstance(v, list) and all(isinstance(x, str) for x in v))) else v
        self._as(uid)
        single = "vnd.pgrst.object" in (req.headers.get("accept") or "")
        sel = self._select(qs)
        where, args = self._filters(qs)
        m = req.method
        if m == "GET":
            rows = self._rows(self.conn.execute(f"select {sel} from {table}{where}{self._order(qs)}", args))
        elif m == "POST":
            body = json.loads(req.post_data or "[]")
            items = body if isinstance(body, list) else [body]
            rows = []
            prefer = req.headers.get("prefer") or ""
            conflict = ""
            if "resolution=merge-duplicates" in prefer:
                keys = qs.get("on_conflict", [None])[0]
                if not keys:
                    keys = ",".join(r[0] for r in self.conn.execute(
                        "select a.attname from pg_index i join pg_attribute a on a.attrelid = i.indrelid and a.attnum = any(i.indkey) "
                        "where i.indrelid = %s::regclass and i.indisprimary", (table,)).fetchall())
                conflict = keys
            for it in items:
                cols = list(it.keys())
                assert all(IDENT.match(c) for c in cols)
                tail = ""
                if conflict:
                    kc = [k.strip() for k in conflict.split(",")]
                    upd = [c for c in cols if c not in kc]
                    tail = f" on conflict ({', '.join(kc)}) do update set " + ", ".join(f'"{c}" = excluded."{c}"' for c in upd)
                cur = self.conn.execute(
                    f"insert into {table} ({', '.join(cols)}) values ({', '.join(['%s'] * len(cols))}){tail} returning {sel}",
                    [self._val(it[c], c) for c in cols])
                rows += self._rows(cur)
            if "return=representation" not in (req.headers.get("prefer") or ""):
                return route.fulfill(status=201, body="")
        elif m == "PATCH":
            body = json.loads(req.post_data or "{}")
            cols = list(body.keys())
            sets = ", ".join(f'"{c}" = %s' for c in cols)
            rows = self._rows(self.conn.execute(f"update {table} set {sets}{where} returning {sel}", [self._val(body[c], c) for c in cols] + args))
            if "return=representation" not in (req.headers.get("prefer") or ""):
                return route.fulfill(status=204, body="")
        elif m == "DELETE":
            self.conn.execute(f"delete from {table}{where}", args)
            return route.fulfill(status=204, body="")
        else:
            return route.fulfill(status=405, json={"message": m})
        if single:
            if not rows:
                return route.fulfill(status=406, json={"code": "PGRST116", "message": "JSON object requested, multiple (or no) rows returned"})
            return route.fulfill(json=rows[0])
        return route.fulfill(json=rows)
