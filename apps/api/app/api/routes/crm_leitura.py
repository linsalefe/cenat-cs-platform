"""Leitura para o CRM comercial: quem já é aluno e se está em dia.

Só telefone, e-mail, curso e situação financeira. Sem CPF, sem cobranças, sem nome.
Protegida por um token próprio (CRM_LEITURA_TOKEN), mandado no cabeçalho X-Crm-Token.
"""
import hmac
import os

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.deps import get_db

router = APIRouter(prefix="/crm", tags=["crm"])


def _token(x_crm_token: str = Header(default="")):
    esperado = os.getenv("CRM_LEITURA_TOKEN", "")
    if not esperado or not hmac.compare_digest(x_crm_token, esperado):
        raise HTTPException(status_code=401, detail="Token inválido")


@router.get("/alunos", dependencies=[Depends(_token)])
def alunos(db: Session = Depends(get_db)):
    # uma linha por matrícula; sem matrícula, vale o curso principal do cadastro
    linhas = db.execute(text("""
        SELECT s.phone, s.email, coalesce(c.name, s.primary_course_name) AS curso, s.financial_status, coalesce(s.overdue_value, 0) AS vencido
        FROM students s
        LEFT JOIN enrollments e ON e.student_id = s.id
        LEFT JOIN courses c ON c.id = e.course_id
        WHERE s.phone IS NOT NULL OR s.email IS NOT NULL
    """)).mappings().all()
    return {"itens": [{"telefone": r["phone"], "email": r["email"], "curso": r["curso"], "situacao": r["financial_status"],
                       "vencido": float(r["vencido"])} for r in linhas]}
