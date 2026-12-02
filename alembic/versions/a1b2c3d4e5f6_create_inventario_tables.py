"""create_inventario_tables

Revision ID: a1b2c3d4e5f6
Revises: 9a1b2c3d4e5f
Create Date: 2026-12-02 12:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, None] = "9a1b2c3d4e5f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "equipamentos",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("escola_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sn", sa.String(length=120), nullable=False),
        sa.Column("numero", sa.String(length=50), nullable=True),
        sa.Column("tipo", sa.String(length=120), nullable=False),
        sa.Column("nota_fiscal", sa.String(length=100), nullable=True),
        sa.Column("curso", sa.String(length=150), nullable=True),
        sa.Column("local", sa.String(length=150), nullable=False),
        sa.Column("local_padrao", sa.String(length=150), nullable=False),
        sa.Column("alunos_responsaveis", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("user_auditor", sa.String(length=150), nullable=True),
        sa.Column("auditar_diario", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["escola_id"], ["escolas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("escola_id", "sn", name="uq_equipamentos_escola_sn"),
    )
    op.create_index(op.f("ix_equipamentos_escola_id"), "equipamentos", ["escola_id"], unique=False)
    op.create_index(op.f("ix_equipamentos_sn"), "equipamentos", ["sn"], unique=False)
    op.create_index(op.f("ix_equipamentos_status"), "equipamentos", ["status"], unique=False)

    op.create_table(
        "solicitacoes_termo",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("escola_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("protocolo", sa.String(length=50), nullable=False),
        sa.Column("token_assinatura", sa.String(length=120), nullable=False),
        sa.Column("finalidade", sa.String(length=60), nullable=False),
        sa.Column("descricao_uso", sa.Text(), nullable=True),
        sa.Column("local_destino", sa.String(length=150), nullable=False),
        sa.Column("responsavel_nome", sa.String(length=200), nullable=False),
        sa.Column("responsavel_email", sa.String(length=255), nullable=False),
        sa.Column("data_retirada", sa.DateTime(timezone=True), nullable=False),
        sa.Column("data_prevista_devolucao", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status_termo", sa.String(length=40), nullable=False),
        sa.Column("assinatura_email", sa.String(length=255), nullable=True),
        sa.Column("assinatura_nome", sa.String(length=200), nullable=True),
        sa.Column("assinatura_google_sub", sa.String(length=120), nullable=True),
        sa.Column("assinatura_data", sa.DateTime(timezone=True), nullable=True),
        sa.Column("assinatura_ip", sa.String(length=64), nullable=True),
        sa.Column("termo_hash_sha256", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["escola_id"], ["escolas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("protocolo"),
        sa.UniqueConstraint("token_assinatura"),
    )
    op.create_index(op.f("ix_solicitacoes_termo_escola_id"), "solicitacoes_termo", ["escola_id"], unique=False)
    op.create_index(op.f("ix_solicitacoes_termo_protocolo"), "solicitacoes_termo", ["protocolo"], unique=True)
    op.create_index(op.f("ix_solicitacoes_termo_status_termo"), "solicitacoes_termo", ["status_termo"], unique=False)
    op.create_index(op.f("ix_solicitacoes_termo_token_assinatura"), "solicitacoes_termo", ["token_assinatura"], unique=True)

    op.create_table(
        "solicitacao_itens",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("solicitacao_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("equipamento_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("devolvido", sa.Boolean(), nullable=False),
        sa.Column("data_devolucao", sa.DateTime(timezone=True), nullable=True),
        sa.Column("observacao_devolucao", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["equipamento_id"], ["equipamentos.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["solicitacao_id"], ["solicitacoes_termo.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_solicitacao_itens_equipamento_id"), "solicitacao_itens", ["equipamento_id"], unique=False)
    op.create_index(op.f("ix_solicitacao_itens_solicitacao_id"), "solicitacao_itens", ["solicitacao_id"], unique=False)

    op.create_table(
        "auditorias",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("escola_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("data_auditoria", sa.DateTime(timezone=True), nullable=False),
        sa.Column("auditor_nome", sa.String(length=200), nullable=False),
        sa.Column("auditor_email", sa.String(length=255), nullable=True),
        sa.Column("filtro_local", sa.String(length=150), nullable=False),
        sa.Column("filtro_tipo", sa.String(length=150), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("finalizada_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["escola_id"], ["escolas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_auditorias_escola_id"), "auditorias", ["escola_id"], unique=False)
    op.create_index(op.f("ix_auditorias_status"), "auditorias", ["status"], unique=False)

    op.create_table(
        "auditoria_itens",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("auditoria_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("equipamento_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status_conferencia", sa.String(length=30), nullable=False),
        sa.Column("conferido_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("solicitacao_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(["auditoria_id"], ["auditorias.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["equipamento_id"], ["equipamentos.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["solicitacao_id"], ["solicitacoes_termo.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_auditoria_itens_auditoria_id"), "auditoria_itens", ["auditoria_id"], unique=False)
    op.create_index(op.f("ix_auditoria_itens_equipamento_id"), "auditoria_itens", ["equipamento_id"], unique=False)
    op.create_index(op.f("ix_auditoria_itens_status_conferencia"), "auditoria_itens", ["status_conferencia"], unique=False)

    op.create_table(
        "termos_ocorrencia",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("escola_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("auditoria_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("protocolo", sa.String(length=50), nullable=False),
        sa.Column("tipo_ocorrencia", sa.String(length=50), nullable=False),
        sa.Column("data_ocorrencia", sa.DateTime(timezone=True), nullable=False),
        sa.Column("auditor_nome", sa.String(length=200), nullable=False),
        sa.Column("local_auditado", sa.String(length=150), nullable=False),
        sa.Column("tipo_auditado", sa.String(length=150), nullable=False),
        sa.Column("equipamentos_ausentes", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("numero_bo", sa.String(length=100), nullable=True),
        sa.Column("numero_patrimonio", sa.String(length=100), nullable=True),
        sa.Column("resolucao_tipo", sa.String(length=80), nullable=True),
        sa.Column("resolucao_observacao", sa.Text(), nullable=True),
        sa.Column("resolvido_por", sa.String(length=200), nullable=True),
        sa.Column("resolvido_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["auditoria_id"], ["auditorias.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["escola_id"], ["escolas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("protocolo"),
    )
    op.create_index(op.f("ix_termos_ocorrencia_auditoria_id"), "termos_ocorrencia", ["auditoria_id"], unique=False)
    op.create_index(op.f("ix_termos_ocorrencia_escola_id"), "termos_ocorrencia", ["escola_id"], unique=False)
    op.create_index(op.f("ix_termos_ocorrencia_protocolo"), "termos_ocorrencia", ["protocolo"], unique=True)
    op.create_index(op.f("ix_termos_ocorrencia_status"), "termos_ocorrencia", ["status"], unique=False)


def downgrade() -> None:
    op.drop_table("termos_ocorrencia")
    op.drop_table("auditoria_itens")
    op.drop_table("auditorias")
    op.drop_table("solicitacao_itens")
    op.drop_table("solicitacoes_termo")
    op.drop_table("equipamentos")
