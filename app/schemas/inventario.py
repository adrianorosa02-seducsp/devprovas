from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from uuid import UUID

from pydantic import BaseModel, Field


class EquipamentoBase(BaseModel):
    sn: str = Field(..., max_length=120)
    numero: Optional[str] = Field(default="", max_length=50)
    tipo: str = Field(default="Equipamento", max_length=120)
    nota_fiscal: Optional[str] = Field(default="", max_length=100)
    curso: Optional[str] = Field(default="", max_length=150)
    local: Optional[str] = Field(default="", max_length=150)
    local_padrao: Optional[str] = Field(default="", max_length=150)
    alunos_responsaveis: Optional[Dict[str, Any]] = Field(
        default_factory=lambda: {"manha": None, "tarde": None, "noite": None}
    )
    user_auditor: Optional[str] = Field(default="", max_length=150)
    auditar_diario: Union[bool, str] = True
    status: Optional[str] = Field(default="disponivel", max_length=30)


class EquipamentoCreate(EquipamentoBase):
    escola_id: UUID


class EquipamentoUpdate(BaseModel):
    escola_id: Optional[UUID] = None
    sn: Optional[str] = Field(default=None, max_length=120)
    numero: Optional[str] = Field(default=None, max_length=50)
    tipo: Optional[str] = Field(default=None, max_length=120)
    nota_fiscal: Optional[str] = Field(default=None, max_length=100)
    curso: Optional[str] = Field(default=None, max_length=150)
    local: Optional[str] = Field(default=None, max_length=150)
    local_padrao: Optional[str] = Field(default=None, max_length=150)
    alunos_responsaveis: Optional[Dict[str, Any]] = None
    user_auditor: Optional[str] = Field(default=None, max_length=150)
    auditar_diario: Optional[Union[bool, str]] = None
    status: Optional[str] = Field(default=None, max_length=30)


class EquipamentoRead(BaseModel):
    id: UUID
    escola_id: UUID
    sn: str
    numero: Optional[str] = ""
    tipo: str
    nota_fiscal: Optional[str] = ""
    curso: Optional[str] = ""
    local: str
    local_padrao: str
    alunos_responsaveis: Dict[str, Any] = Field(
        default_factory=lambda: {"manha": None, "tarde": None, "noite": None}
    )
    user_auditor: Optional[str] = ""
    auditar_diario: bool
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class EquipamentoImportRequest(BaseModel):
    escola_id: UUID
    equipamentos: List[EquipamentoBase]


class EquipamentoExclusaoLoteRequest(BaseModel):
    escola_id: Optional[UUID] = None
    ids: List[UUID]


class AuditoriaIniciarRequest(BaseModel):
    escola_id: UUID
    local: Optional[str] = None
    tipo: Optional[str] = None
    auditor_nome: Optional[str] = "Auditor"
    auditor_email: Optional[str] = ""


class AuditoriaConferirRequest(BaseModel):
    codigo: str


class AuditoriaFinalizarRequest(BaseModel):
    observacao_ocorrencia: Optional[str] = ""


class TermoOcorrenciaUpdate(BaseModel):
    status: Optional[str] = None
    numero_bo: Optional[str] = None
    numero_patrimonio: Optional[str] = None
    resolucao_tipo: Optional[str] = None
    resolucao_observacao: Optional[str] = None
    resolvido_por: Optional[str] = None


class TermoOcorrenciaRead(BaseModel):
    id: UUID
    escola_id: UUID
    escola_nome: Optional[str] = ""
    auditoria_id: Optional[UUID] = None
    protocolo: str
    tipo_ocorrencia: str
    data_ocorrencia: datetime
    auditor_nome: str
    local_auditado: str
    tipo_auditado: str
    equipamentos_ausentes: List[Dict[str, Any]]
    observacao: Optional[str] = ""
    status: str
    numero_bo: Optional[str] = ""
    numero_patrimonio: Optional[str] = ""
    resolucao_tipo: Optional[str] = ""
    resolucao_observacao: Optional[str] = ""
    resolvido_por: Optional[str] = ""
    resolvido_em: Optional[datetime] = None

    class Config:
        from_attributes = True


class SolicitacaoTermoCreate(BaseModel):
    escola_id: UUID
    equipamento_ids: List[UUID]
    finalidade: str = Field(..., max_length=60)
    descricao_uso: Optional[str] = ""
    local_destino: str = Field(..., max_length=150)
    responsavel_nome: str = Field(..., max_length=200)
    responsavel_email: str = Field(..., max_length=255)
    data_retirada: Optional[datetime] = None
    data_prevista_devolucao: Optional[datetime] = None


class SolicitacaoItemRead(BaseModel):
    equipamento_id: UUID
    sn: str
    numero: Optional[str] = ""
    tipo: str
    local_padrao: str
    devolvido: bool
    data_devolucao: Optional[datetime] = None
    observacao_devolucao: Optional[str] = ""


class SolicitacaoTermoRead(BaseModel):
    id: UUID
    escola_id: UUID
    escola_nome: Optional[str] = ""
    protocolo: str
    token_assinatura: str
    finalidade: str
    descricao_uso: Optional[str] = ""
    local_destino: str
    responsavel_nome: str
    responsavel_email: str
    data_retirada: datetime
    data_prevista_devolucao: Optional[datetime] = None
    status_termo: str
    assinatura_email: Optional[str] = None
    assinatura_nome: Optional[str] = None
    assinatura_google_sub: Optional[str] = None
    assinatura_data: Optional[datetime] = None
    termo_hash_sha256: Optional[str] = None
    email_agendado: Optional[bool] = None
    email_mensagem: Optional[str] = None
    itens: List[SolicitacaoItemRead]

    class Config:
        from_attributes = True


class AssinarTermoGoogleRequest(BaseModel):
    id_token: Optional[str] = None
    email: Optional[str] = None
    nome: Optional[str] = None
    sub: Optional[str] = None


class DevolverItensTermoRequest(BaseModel):
    equipamento_ids: List[UUID]
    observacao: Optional[str] = ""
