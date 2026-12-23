import sqlite3, json
from contextlib import contextmanager
from .config import Settings, ROOT

class Database:
    """SQLite development adapter / PostgreSQL deployment adapter; same portable schema."""
    def __init__(self, settings: Settings):
        self.settings = settings
        self.pg = bool(settings.database_url)
        settings.data_dir.mkdir(parents=True, exist_ok=True)
    @contextmanager
    def connection(self):
        if self.pg:
            import psycopg
            from psycopg.rows import dict_row
            conn = psycopg.connect(self.settings.database_url, row_factory=dict_row)
        else:
            conn = sqlite3.connect(self.settings.data_dir / "resumeiq.sqlite3", timeout=20)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA busy_timeout=20000")
        try:
            yield Conn(conn, self.pg)
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()
    def initialise(self):
        schema = (ROOT / "database/schema.sql").read_text()
        roles = json.loads((ROOT / "database/seeds/roles.json").read_text())
        with self.connection() as c:
            for statement in schema.split(";"):
                if statement.strip(): c.execute(statement)
            for domain in sorted({r["domain"] for r in roles}):
                c.execute("INSERT INTO domains(name) VALUES(?) ON CONFLICT(name) DO NOTHING", (domain,))
            for r in roles:
                c.execute("INSERT INTO job_roles(id,title,domain,skills) VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title,domain=excluded.domain,skills=excluded.skills",
                          (r["id"],r["title"],r["domain"],r["skills"]))

class Conn:
    def __init__(self, conn, pg): self.conn,self.pg=conn,pg
    def execute(self, sql, args=()):
        return self.conn.execute(sql.replace("?", "%s") if self.pg else sql, args)
    def one(self, sql, args=()):
        row=self.execute(sql,args).fetchone()
        return dict(row) if row else None
    def all(self, sql, args=()):
        return [dict(row) for row in self.execute(sql,args).fetchall()]
