import sqlite3
from app.core.config import LEGAL_CASES_DB
from app.common.logger import logger


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(LEGAL_CASES_DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = _get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS legal_cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_type TEXT NOT NULL,
            keywords TEXT NOT NULL,
            fact_summary TEXT NOT NULL,
            legal_basis TEXT NOT NULL,
            conclusion TEXT NOT NULL,
            difficulty TEXT DEFAULT 'common'
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_case_type ON legal_cases(case_type)")
    conn.commit()
    conn.close()


def insert_cases(cases: list[dict]) -> None:
    conn = _get_conn()
    for c in cases:
        conn.execute(
            "INSERT INTO legal_cases (case_type, keywords, fact_summary, legal_basis, conclusion, difficulty) VALUES (?, ?, ?, ?, ?, ?)",
            (c["case_type"], c["keywords"], c["fact_summary"], c["legal_basis"], c["conclusion"], c.get("difficulty", "common")),
        )
    conn.commit()
    conn.close()
    logger.info(f"Inserted {len(cases)} cases into legal_cases DB")


def search_cases(case_type: str | None = None, keywords: str | None = None, limit: int = 5) -> list[dict]:
    conn = _get_conn()
    clauses = []
    params = []
    if case_type:
        clauses.append("case_type = ?")
        params.append(case_type)
    if keywords:
        kw_list = [kw.strip() for kw in keywords.replace(",", " ").split() if kw.strip()]
        if kw_list:
            like_clauses = " OR ".join(["keywords LIKE ?" for _ in kw_list])
            clauses.append(f"({like_clauses})")
            params.extend([f"%{kw}%" for kw in kw_list])
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    query = f"SELECT * FROM legal_cases{where} ORDER BY id DESC LIMIT ?"
    params.append(limit)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_case_count() -> int:
    conn = _get_conn()
    count = conn.execute("SELECT COUNT(*) FROM legal_cases").fetchone()[0]
    conn.close()
    return count
