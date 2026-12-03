import base64
import hashlib
import json
import os
import secrets
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.services.email_service import (
    enviar_email_termo_assinatura,
    montar_link_termo,
    smtp_esta_configurado,
)
from app.models.models import (
    Auditoria,
    AuditoriaItem,
    Equipamento,
    SolicitacaoItem,
    SolicitacaoTermo,
    TermoOcorrencia,
)
from app.routers.common import get_model_or_404
from app.schemas.inventario import (
    AssinarTermoGoogleRequest,
    AuditoriaConferirRequest,
    AuditoriaFinalizarRequest,
    AuditoriaIniciarRequest,
    DevolverItensTermoRequest,
    EquipamentoCreate,
    EquipamentoExclusaoLoteRequest,
    EquipamentoImportRequest,
    EquipamentoRead,
    EquipamentoUpdate,
    SolicitacaoItemRead,
    SolicitacaoTermoCreate,
    SolicitacaoTermoRead,
    TermoOcorrenciaRead,
    TermoOcorrenciaUpdate,
)

router = APIRouter(prefix="/inventario", tags=["inventario"])

DOMINIOS_PERMITIDOS = {"prof.educacao.sp.gov.br", "servidor.educacao.sp.gov.br"}


def _parse_auditar_diario(valor: Any) -> bool:
    if isinstance(valor, bool):
        return valor
    return str(valor or "").strip().upper() in {"S", "SIM", "TRUE", "1"}


def _gerar_protocolo(prefixo: str) -> str:
    ano = datetime.now(timezone.utc).year
    num = secrets.randbelow(9000) + 1000
    sufixo = secrets.token_hex(2).upper()
    return f"{prefixo}-{ano}-{num}{sufixo}"


def _serialize_equipamento(eq: Equipamento) -> Dict[str, Any]:
    return {
        "id": str(eq.id),
        "escola_id": str(eq.escola_id),
        "sn": eq.sn,
        "numero": eq.numero or "",
        "tipo": eq.tipo,
        "nota_fiscal": eq.nota_fiscal or "",
        "curso": eq.curso or "",
        "local": eq.local,
        "local_padrao": eq.local_padrao,
        "alunos_responsaveis": eq.alunos_responsaveis or {"manha": None, "tarde": None, "noite": None},
        "user_auditor": eq.user_auditor or "",
        "auditar_diario": eq.auditar_diario,
        "status": eq.status,
    }


def _serialize_termo(termo: SolicitacaoTermo) -> SolicitacaoTermoRead:
    itens_read = []
    for item in termo.itens:
        eq = item.equipamento
        itens_read.append(
            SolicitacaoItemRead(
                equipamento_id=item.equipamento_id,
                sn=eq.sn if eq else "",
                numero=(eq.numero or "") if eq else "",
                tipo=eq.tipo if eq else "",
                local_padrao=eq.local_padrao if eq else "",
                devolvido=item.devolvido,
                data_devolucao=item.data_devolucao,
                observacao_devolucao=item.observacao_devolucao or "",
            )
        )
    return SolicitacaoTermoRead(
        id=termo.id,
        escola_id=termo.escola_id,
        escola_nome=termo.escola.nome if getattr(termo, 'escola', None) else "",
        protocolo=termo.protocolo,
        token_assinatura=termo.token_assinatura,
        finalidade=termo.finalidade,
        descricao_uso=termo.descricao_uso or "",
        local_destino=termo.local_destino,
        responsavel_nome=termo.responsavel_nome,
        responsavel_email=termo.responsavel_email,
        data_retirada=termo.data_retirada,
        data_prevista_devolucao=termo.data_prevista_devolucao,
        status_termo=termo.status_termo,
        assinatura_email=termo.assinatura_email,
        assinatura_nome=termo.assinatura_nome,
        assinatura_google_sub=termo.assinatura_google_sub,
        assinatura_data=termo.assinatura_data,
        termo_hash_sha256=termo.termo_hash_sha256,
        itens=itens_read,
    )


def _decode_jwt_payload(token: str) -> Dict[str, Any]:
    partes = token.split(".")
    if len(partes) != 3:
        raise HTTPException(status_code=400, detail="id_token JWT inválido.")
    payload_b64 = partes[1]
    padding = "=" * (-len(payload_b64) % 4)
    try:
        decoded = base64.urlsafe_b64decode(payload_b64 + padding).decode("utf-8")
        return json.loads(decoded)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Falha ao decodificar id_token: {exc}")


# =============================================================================
# EQUIPAMENTOS
# =============================================================================

@router.get("/equipamentos", response_model=List[EquipamentoRead])
def listar_equipamentos(
    escola_id: UUID = Query(...),
    local: Optional[str] = Query(None),
    tipo: Optional[str] = Query(None),
    auditar_diario: Optional[bool] = Query(None),
    status_eq: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
) -> List[Equipamento]:
    stmt = select(Equipamento).where(Equipamento.escola_id == escola_id)
    if local:
        stmt = stmt.where(Equipamento.local_padrao == local)
    if tipo:
        stmt = stmt.where(Equipamento.tipo == tipo)
    if auditar_diario is not None:
        stmt = stmt.where(Equipamento.auditar_diario == auditar_diario)
    if status_eq:
        stmt = stmt.where(Equipamento.status == status_eq)
    stmt = stmt.order_by(Equipamento.numero.asc(), Equipamento.sn.asc())
    return db.scalars(stmt).all()


@router.post("/equipamentos", response_model=EquipamentoRead, status_code=status.HTTP_201_CREATED)
def criar_equipamento(payload: EquipamentoCreate, db: Session = Depends(get_db)) -> Equipamento:
    sn_limpo = payload.sn.strip().upper()
    existente = db.scalar(
        select(Equipamento).where(
            Equipamento.escola_id == payload.escola_id,
            Equipamento.sn == sn_limpo,
        )
    )
    if existente:
        raise HTTPException(
            status_code=409,
            detail=f"Já existe um equipamento com o SN {sn_limpo} nesta escola.",
        )

    eq = Equipamento(
        escola_id=payload.escola_id,
        sn=sn_limpo,
        numero=(payload.numero or "").strip(),
        tipo=(payload.tipo or "Equipamento").strip(),
        nota_fiscal=(payload.nota_fiscal or "").strip(),
        curso=(payload.curso or "").strip(),
        local=(payload.local or payload.local_padrao or "").strip(),
        local_padrao=(payload.local_padrao or payload.local or "").strip(),
        alunos_responsaveis=payload.alunos_responsaveis or {"manha": None, "tarde": None, "noite": None},
        user_auditor=(payload.user_auditor or "").strip(),
        auditar_diario=_parse_auditar_diario(payload.auditar_diario),
        status=(payload.status or "disponivel").strip(),
    )
    db.add(eq)
    db.commit()
    db.refresh(eq)
    return eq


@router.put("/equipamentos/{equipamento_id}", response_model=EquipamentoRead)
def atualizar_equipamento(
    equipamento_id: UUID,
    payload: EquipamentoUpdate,
    db: Session = Depends(get_db),
) -> Equipamento:
    eq = get_model_or_404(db, Equipamento, equipamento_id)
    dados = payload.dict(exclude_unset=True)
    if "sn" in dados and dados["sn"] is not None:
        dados["sn"] = dados["sn"].strip().upper()
    if "auditar_diario" in dados and dados["auditar_diario"] is not None:
        dados["auditar_diario"] = _parse_auditar_diario(dados["auditar_diario"])
    for campo, valor in dados.items():
        if campo != "escola_id":
            setattr(eq, campo, valor)
    db.commit()
    db.refresh(eq)
    return eq


@router.post("/equipamentos/importar")
def importar_equipamentos_lote(
    payload: EquipamentoImportRequest,
    db: Session = Depends(get_db),
) -> Dict[str, int]:
    inseridos = 0
    atualizados = 0

    for item in payload.equipamentos:
        sn_limpo = (item.sn or "").strip().upper()
        if not sn_limpo:
            continue
        auditar = _parse_auditar_diario(item.auditar_diario)
        existente = db.scalar(
            select(Equipamento).where(
                Equipamento.escola_id == payload.escola_id,
                Equipamento.sn == sn_limpo,
            )
        )
        if existente:
            existente.numero = (item.numero or existente.numero or "").strip()
            existente.tipo = (item.tipo or existente.tipo or "Equipamento").strip()
            existente.nota_fiscal = (item.nota_fiscal or existente.nota_fiscal or "").strip()
            existente.curso = (item.curso or existente.curso or "").strip()
            existente.local = (item.local or item.local_padrao or existente.local or "").strip()
            existente.local_padrao = (item.local_padrao or item.local or existente.local_padrao or "").strip()
            if item.alunos_responsaveis is not None:
                existente.alunos_responsaveis = item.alunos_responsaveis
            if item.user_auditor is not None:
                existente.user_auditor = item.user_auditor.strip()
            existente.auditar_diario = auditar
            atualizados += 1
        else:
            novo = Equipamento(
                escola_id=payload.escola_id,
                sn=sn_limpo,
                numero=(item.numero or "").strip(),
                tipo=(item.tipo or "Equipamento").strip(),
                nota_fiscal=(item.nota_fiscal or "").strip(),
                curso=(item.curso or "").strip(),
                local=(item.local or item.local_padrao or "").strip(),
                local_padrao=(item.local_padrao or item.local or "").strip(),
                alunos_responsaveis=item.alunos_responsaveis or {"manha": None, "tarde": None, "noite": None},
                user_auditor=(item.user_auditor or "").strip(),
                auditar_diario=auditar,
                status=(item.status or "disponivel").strip(),
            )
            db.add(novo)
            inseridos += 1

    db.commit()
    return {"inseridos": inseridos, "atualizados": atualizados}


@router.delete("/equipamentos/{equipamento_id}")
def excluir_equipamento(equipamento_id: UUID, db: Session = Depends(get_db)) -> Dict[str, int]:
    eq = get_model_or_404(db, Equipamento, equipamento_id)
    db.delete(eq)
    db.commit()
    return {"excluidos": 1}


@router.post("/equipamentos/excluir-lote")
def excluir_equipamentos_lote(
    payload: EquipamentoExclusaoLoteRequest,
    db: Session = Depends(get_db),
) -> Dict[str, int]:
    if not payload.ids:
        return {"excluidos": 0}
    stmt = select(Equipamento).where(Equipamento.id.in_(payload.ids))
    if payload.escola_id:
        stmt = stmt.where(Equipamento.escola_id == payload.escola_id)
    equipamentos = db.scalars(stmt).all()
    for eq in equipamentos:
        db.delete(eq)
    db.commit()
    return {"excluidos": len(equipamentos)}


# =============================================================================
# AUDITORIA DIÁRIA
# =============================================================================

@router.post("/auditorias/iniciar")
def iniciar_auditoria(
    payload: AuditoriaIniciarRequest,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    stmt = select(Equipamento).where(
        Equipamento.escola_id == payload.escola_id,
        Equipamento.auditar_diario.is_(True),
    )
    if payload.local:
        stmt = stmt.where(Equipamento.local_padrao == payload.local)
    if payload.tipo:
        stmt = stmt.where(Equipamento.tipo == payload.tipo)
    candidatos = db.scalars(stmt.order_by(Equipamento.numero.asc(), Equipamento.sn.asc())).all()

    termos_ativos = db.scalars(
        select(SolicitacaoTermo)
        .options(selectinload(SolicitacaoTermo.itens))
        .where(
            SolicitacaoTermo.escola_id == payload.escola_id,
            SolicitacaoTermo.status_termo.in_(["ativo", "devolvido_parcial"]),
        )
    ).all()

    termo_por_eq: Dict[UUID, SolicitacaoTermo] = {}
    for termo in termos_ativos:
        for item in termo.itens:
            if not item.devolvido:
                termo_por_eq[item.equipamento_id] = termo

    auditoria = Auditoria(
        escola_id=payload.escola_id,
        data_auditoria=datetime.now(timezone.utc),
        auditor_nome=(payload.auditor_nome or "Auditor").strip(),
        auditor_email=(payload.auditor_email or "").strip(),
        filtro_local=payload.local or "Todos",
        filtro_tipo=payload.tipo or "Todos",
        status="em_andamento",
    )
    db.add(auditoria)
    db.flush()

    pendentes = []
    emprestados = []

    for eq in candidatos:
        termo_ativo = termo_por_eq.get(eq.id)
        if termo_ativo or eq.status == "emprestado":
            db.add(
                AuditoriaItem(
                    auditoria_id=auditoria.id,
                    equipamento_id=eq.id,
                    status_conferencia="emprestado_externo",
                    solicitacao_id=termo_ativo.id if termo_ativo else None,
                )
            )
            eq_dict = _serialize_equipamento(eq)
            eq_dict["alocacao"] = (
                {
                    "protocolo": termo_ativo.protocolo,
                    "finalidade": termo_ativo.finalidade,
                    "responsavel_nome": termo_ativo.responsavel_nome,
                    "local_destino": termo_ativo.local_destino,
                    "data_prevista_devolucao": (
                        termo_ativo.data_prevista_devolucao.isoformat()
                        if termo_ativo.data_prevista_devolucao
                        else None
                    ),
                }
                if termo_ativo
                else {
                    "protocolo": "SEM-TERMO",
                    "finalidade": "Uso Externo",
                    "responsavel_nome": "Não informado",
                    "local_destino": eq.local,
                    "data_prevista_devolucao": None,
                }
            )
            emprestados.append(eq_dict)
        else:
            db.add(
                AuditoriaItem(
                    auditoria_id=auditoria.id,
                    equipamento_id=eq.id,
                    status_conferencia="pendente",
                )
            )
            eq_dict = _serialize_equipamento(eq)
            eq_dict["conferido"] = False
            pendentes.append(eq_dict)

    db.commit()
    return {
        "auditoria_id": str(auditoria.id),
        "escola_id": str(payload.escola_id),
        "pendentes": pendentes,
        "emprestados": emprestados,
        "total_esperado_fisico": len(pendentes),
        "total_emprestados": len(emprestados),
    }


@router.post("/auditorias/{auditoria_id}/conferir")
def conferir_item_auditoria(
    auditoria_id: UUID,
    payload: AuditoriaConferirRequest,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    aud = get_model_or_404(db, Auditoria, auditoria_id)
    codigo = (payload.codigo or "").strip().upper()
    if not codigo:
        raise HTTPException(status_code=400, detail="Código não informado.")

    eq = db.scalar(
        select(Equipamento).where(
            Equipamento.escola_id == aud.escola_id,
            (Equipamento.sn == codigo) | (Equipamento.numero == codigo),
        )
    )
    if not eq:
        raise HTTPException(
            status_code=404,
            detail=f'Código "{payload.codigo}" não encontrado no inventário desta escola.',
        )

    item_aud = db.scalar(
        select(AuditoriaItem).where(
            AuditoriaItem.auditoria_id == aud.id,
            AuditoriaItem.equipamento_id == eq.id,
        )
    )
    if not item_aud:
        raise HTTPException(
            status_code=400,
            detail=f"Equipamento {eq.numero or eq.sn} ({eq.local_padrao}) não pertence à lista desta auditoria.",
        )

    if item_aud.status_conferencia == "ok":
        return {
            "status": "ja_conferido",
            "equipamento": _serialize_equipamento(eq),
            "mensagem": f"Item {eq.numero or eq.sn} já foi bipado nesta auditoria.",
        }

    if item_aud.status_conferencia == "emprestado_externo":
        termo_ativo = None
        if item_aud.solicitacao_id:
            termo_ativo = db.get(SolicitacaoTermo, item_aud.solicitacao_id)
        resp_nome = termo_ativo.responsavel_nome if termo_ativo else "Responsável não identificado"

        ocorrencias_aud = db.scalars(
            select(TermoOcorrencia).where(
                TermoOcorrencia.auditoria_id == aud.id,
                TermoOcorrencia.tipo_ocorrencia == "devolucao_sem_baixa",
            )
        ).all()
        ja_gerou = any(
            any(x.get("id") == str(eq.id) for x in (o.equipamentos_ausentes or []))
            for o in ocorrencias_aud
        )

        ocorrencia_gerada = None
        if not ja_gerou:
            ocorrencia_gerada = TermoOcorrencia(
                escola_id=aud.escola_id,
                auditoria_id=aud.id,
                protocolo=_gerar_protocolo("OCOR"),
                tipo_ocorrencia="devolucao_sem_baixa",
                data_ocorrencia=datetime.now(timezone.utc),
                auditor_nome=aud.auditor_nome,
                local_auditado=aud.filtro_local,
                tipo_auditado=aud.filtro_tipo,
                observacao=(
                    f"Equipamento bipado na escola constando como emprestado para {resp_nome} "
                    f"({termo_ativo.protocolo if termo_ativo else 'sem termo'}). "
                    "Possível devolução sem notificação ao responsável."
                ),
                equipamentos_ausentes=[
                    {
                        "id": str(eq.id),
                        "sn": eq.sn,
                        "numero": eq.numero or "",
                        "tipo": eq.tipo,
                        "local_padrao": eq.local_padrao,
                    }
                ],
                status="aberto",
                numero_patrimonio=eq.numero or "",
            )
            db.add(ocorrencia_gerada)
            db.commit()
            db.refresh(ocorrencia_gerada)

        return {
            "status": "emprestado",
            "equipamento": _serialize_equipamento(eq),
            "responsavel_nome": resp_nome,
            "ocorrencia": TermoOcorrenciaRead.from_orm(ocorrencia_gerada).dict() if ocorrencia_gerada else None,
            "mensagem": f"Consta como emprestado para {resp_nome}. Ocorrência registrada (devolução sem notificar o responsável).",
        }

    item_aud.status_conferencia = "ok"
    item_aud.conferido_em = datetime.now(timezone.utc)
    eq.user_auditor = aud.auditor_nome
    db.commit()

    restantes = db.scalars(
        select(AuditoriaItem).where(
            AuditoriaItem.auditoria_id == aud.id,
            AuditoriaItem.status_conferencia == "pendente",
        )
    ).all()

    return {
        "status": "ok",
        "equipamento": _serialize_equipamento(eq),
        "restantes": len(restantes),
    }


@router.post("/auditorias/{auditoria_id}/finalizar")
def finalizar_auditoria(
    auditoria_id: UUID,
    payload: AuditoriaFinalizarRequest,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    aud = get_model_or_404(db, Auditoria, auditoria_id)
    pendentes = db.scalars(
        select(AuditoriaItem)
        .options(selectinload(AuditoriaItem.equipamento))
        .where(
            AuditoriaItem.auditoria_id == aud.id,
            AuditoriaItem.status_conferencia == "pendente",
        )
    ).all()

    aud.finalizada_em = datetime.now(timezone.utc)

    if not pendentes:
        aud.status = "concluida_ok"
        db.commit()
        return {"status": "concluida_ok", "ocorrencia": None}

    ausentes_payload = []
    for item in pendentes:
        item.status_conferencia = "ausente"
        eq = item.equipamento
        if eq:
            ausentes_payload.append(
                {
                    "id": str(eq.id),
                    "sn": eq.sn,
                    "numero": eq.numero or "",
                    "tipo": eq.tipo,
                    "local_padrao": eq.local_padrao,
                }
            )

    aud.status = "concluida_com_ocorrencia"
    ocorrencia = TermoOcorrencia(
        escola_id=aud.escola_id,
        auditoria_id=aud.id,
        protocolo=_gerar_protocolo("OCOR"),
        tipo_ocorrencia="ausencia_auditoria",
        data_ocorrencia=datetime.now(timezone.utc),
        auditor_nome=aud.auditor_nome,
        local_auditado=aud.filtro_local,
        tipo_auditado=aud.filtro_tipo,
        observacao=payload.observacao_ocorrencia or "Equipamentos não localizados durante a auditoria diária.",
        equipamentos_ausentes=ausentes_payload,
        status="aberto",
    )
    db.add(ocorrencia)
    db.commit()
    db.refresh(ocorrencia)

    return {
        "status": "concluida_com_ocorrencia",
        "ocorrencia": TermoOcorrenciaRead.from_orm(ocorrencia).dict(),
    }


# =============================================================================
# OCORRÊNCIAS
# =============================================================================

def _serialize_ocorrencia(oco: TermoOcorrencia) -> TermoOcorrenciaRead:
    data = TermoOcorrenciaRead.from_orm(oco)
    data.escola_nome = oco.escola.nome if getattr(oco, "escola", None) else ""
    return data


@router.get("/ocorrencias", response_model=List[TermoOcorrenciaRead])
def listar_ocorrencias(
    escola_id: UUID = Query(...),
    db: Session = Depends(get_db),
) -> List[TermoOcorrenciaRead]:
    stmt = (
        select(TermoOcorrencia)
        .options(selectinload(TermoOcorrencia.escola))
        .where(TermoOcorrencia.escola_id == escola_id)
        .order_by(TermoOcorrencia.data_ocorrencia.desc())
    )
    return [_serialize_ocorrencia(o) for o in db.scalars(stmt).all()]


@router.put("/ocorrencias/{ocorrencia_id}", response_model=TermoOcorrenciaRead)
def atualizar_ocorrencia(
    ocorrencia_id: UUID,
    payload: TermoOcorrenciaUpdate,
    db: Session = Depends(get_db),
) -> TermoOcorrencia:
    oco = get_model_or_404(db, TermoOcorrencia, ocorrencia_id)
    dados = payload.dict(exclude_unset=True)
    for campo, valor in dados.items():
        if isinstance(valor, str):
            valor = valor.strip()
        setattr(oco, campo, valor)
    if dados.get("status") == "resolvido" and not oco.resolvido_em:
        oco.resolvido_em = datetime.now(timezone.utc)
    db.commit()
    db.refresh(oco)
    return oco


# =============================================================================
# SOLICITAÇÕES, EMPRÉSTIMOS E TERMOS ONLINE
# =============================================================================

@router.get("/termos", response_model=List[SolicitacaoTermoRead])
def listar_termos(
    escola_id: UUID = Query(...),
    db: Session = Depends(get_db),
) -> List[SolicitacaoTermoRead]:
    termos = db.scalars(
        select(SolicitacaoTermo)
        .options(selectinload(SolicitacaoTermo.escola), selectinload(SolicitacaoTermo.itens).selectinload(SolicitacaoItem.equipamento))
        .where(SolicitacaoTermo.escola_id == escola_id)
        .order_by(SolicitacaoTermo.created_at.desc())
    ).all()
    return [_serialize_termo(t) for t in termos]


def _dados_email_termo(termo_read: SolicitacaoTermoRead) -> Dict[str, Any]:
    fmt = lambda dt: dt.strftime("%d/%m/%Y %H:%M") if dt else "Não informada"
    return {
        "destinatario": termo_read.responsavel_email,
        "responsavel_nome": termo_read.responsavel_nome,
        "escola_nome": termo_read.escola_nome or "Unidade Escolar",
        "protocolo": termo_read.protocolo,
        "finalidade": termo_read.finalidade,
        "local_destino": termo_read.local_destino,
        "data_retirada": fmt(termo_read.data_retirada),
        "data_prevista_devolucao": fmt(termo_read.data_prevista_devolucao),
        "itens": [i.dict() for i in termo_read.itens],
        "link_assinatura": montar_link_termo(termo_read.token_assinatura),
    }


@router.post("/termos", response_model=SolicitacaoTermoRead, status_code=status.HTTP_201_CREATED)
def criar_termo(
    payload: SolicitacaoTermoCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> SolicitacaoTermoRead:
    equipamentos = db.scalars(
        select(Equipamento).where(
            Equipamento.escola_id == payload.escola_id,
            Equipamento.id.in_(payload.equipamento_ids),
        )
    ).all()
    if not equipamentos:
        raise HTTPException(status_code=400, detail="Selecione ao menos um equipamento desta escola.")

    termo = SolicitacaoTermo(
        escola_id=payload.escola_id,
        protocolo=_gerar_protocolo("TERM"),
        token_assinatura=f"tk_{secrets.token_urlsafe(20)}",
        finalidade=payload.finalidade.strip(),
        descricao_uso=(payload.descricao_uso or "").strip(),
        local_destino=payload.local_destino.strip(),
        responsavel_nome=payload.responsavel_nome.strip(),
        responsavel_email=payload.responsavel_email.strip().lower(),
        data_retirada=payload.data_retirada or datetime.now(timezone.utc),
        data_prevista_devolucao=payload.data_prevista_devolucao,
        status_termo="aguardando_assinatura",
    )
    db.add(termo)
    db.flush()

    for eq in equipamentos:
        db.add(SolicitacaoItem(solicitacao_id=termo.id, equipamento_id=eq.id, devolvido=False))

    db.commit()
    termo_carregado = db.scalar(
        select(SolicitacaoTermo)
        .options(selectinload(SolicitacaoTermo.escola), selectinload(SolicitacaoTermo.itens).selectinload(SolicitacaoItem.equipamento))
        .where(SolicitacaoTermo.id == termo.id)
    )
    resultado = _serialize_termo(termo_carregado)
    if smtp_esta_configurado():
        background_tasks.add_task(enviar_email_termo_assinatura, **_dados_email_termo(resultado))
        resultado.email_agendado = True
        resultado.email_mensagem = f"E-mail de assinatura enviado para {resultado.responsavel_email}."
    else:
        resultado.email_agendado = False
        resultado.email_mensagem = "SMTP não configurado no servidor (use o QR Code ou Copiar Link)."
    return resultado


@router.post("/termos/{termo_id}/reenviar-email")
def reenviar_email_termo(termo_id: UUID, db: Session = Depends(get_db)) -> Dict[str, Any]:
    termo = db.scalar(
        select(SolicitacaoTermo)
        .options(selectinload(SolicitacaoTermo.escola), selectinload(SolicitacaoTermo.itens).selectinload(SolicitacaoItem.equipamento))
        .where(SolicitacaoTermo.id == termo_id)
    )
    if not termo:
        raise HTTPException(status_code=404, detail="Termo não encontrado.")
    if termo.status_termo != "aguardando_assinatura":
        raise HTTPException(status_code=400, detail="Este termo não está mais aguardando assinatura.")

    termo_read = _serialize_termo(termo)
    enviado, mensagem = enviar_email_termo_assinatura(**_dados_email_termo(termo_read))
    return {
        "enviado": enviado,
        "mensagem": mensagem,
        "destinatario": termo_read.responsavel_email,
    }


@router.get("/termos/publico/{token}", response_model=SolicitacaoTermoRead)
def obter_termo_publico(token: str, db: Session = Depends(get_db)) -> SolicitacaoTermoRead:
    termo = db.scalar(
        select(SolicitacaoTermo)
        .options(selectinload(SolicitacaoTermo.escola), selectinload(SolicitacaoTermo.itens).selectinload(SolicitacaoItem.equipamento))
        .where(SolicitacaoTermo.token_assinatura == token)
    )
    if not termo:
        raise HTTPException(status_code=404, detail="Termo não encontrado ou link inválido.")
    return _serialize_termo(termo)


@router.post("/termos/publico/{token}/assinar-google", response_model=SolicitacaoTermoRead)
def assinar_termo_google(
    token: str,
    payload: AssinarTermoGoogleRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> SolicitacaoTermoRead:
    termo = db.scalar(
        select(SolicitacaoTermo)
        .options(selectinload(SolicitacaoTermo.escola), selectinload(SolicitacaoTermo.itens).selectinload(SolicitacaoItem.equipamento))
        .where(SolicitacaoTermo.token_assinatura == token)
    )
    if not termo:
        raise HTTPException(status_code=404, detail="Termo não encontrado.")
    if termo.status_termo != "aguardando_assinatura":
        raise HTTPException(status_code=400, detail="Este termo já foi assinado anteriormente.")

    email = (payload.email or "").strip().lower()
    nome = (payload.nome or "").strip()
    sub = (payload.sub or "").strip()

    if payload.id_token:
        claims = _decode_jwt_payload(payload.id_token)
        google_client_id = os.getenv("GOOGLE_CLIENT_ID", "444414247762-pma1jb9maunblvd2haqlqvre9qh62bmq.apps.googleusercontent.com")
        if google_client_id and claims.get("aud") != google_client_id:
            raise HTTPException(status_code=403, detail="Token Google não pertence ao Client ID autorizado.")
        email = (claims.get("email") or email).strip().lower()
        nome = (claims.get("name") or nome).strip()
        sub = (claims.get("sub") or sub).strip()

    if not email or "@" not in email:
        raise HTTPException(status_code=400, detail="E-mail institucional não identificado na assinatura.")

    dominio = email.split("@", 1)[1]
    if dominio not in DOMINIOS_PERMITIDOS:
        raise HTTPException(
            status_code=403,
            detail=f'Domínio "@{dominio}" não autorizado. Utilize uma conta @prof.educacao.sp.gov.br ou @servidor.educacao.sp.gov.br.',
        )

    agora = datetime.now(timezone.utc)
    payload_hash = json.dumps(
        {
            "protocolo": termo.protocolo,
            "responsavel": termo.responsavel_nome,
            "email": email,
            "itens": [i.equipamento.sn for i in termo.itens if i.equipamento],
            "timestamp": agora.isoformat(),
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    hash_sha256 = hashlib.sha256(payload_hash.encode("utf-8")).hexdigest()

    termo.status_termo = "ativo"
    termo.assinatura_email = email
    termo.assinatura_nome = nome or termo.responsavel_nome
    termo.assinatura_google_sub = sub or "google_oauth_sub"
    termo.assinatura_data = agora
    termo.assinatura_ip = request.client.host if request.client else None
    termo.termo_hash_sha256 = hash_sha256

    for item in termo.itens:
        if item.equipamento:
            item.equipamento.status = "emprestado"
            item.equipamento.local = termo.local_destino

    db.commit()
    db.refresh(termo)
    return _serialize_termo(termo)


@router.post("/termos/{termo_id}/devolver", response_model=SolicitacaoTermoRead)
def devolver_itens_termo(
    termo_id: UUID,
    payload: DevolverItensTermoRequest,
    db: Session = Depends(get_db),
) -> SolicitacaoTermoRead:
    termo = db.scalar(
        select(SolicitacaoTermo)
        .options(selectinload(SolicitacaoTermo.escola), selectinload(SolicitacaoTermo.itens).selectinload(SolicitacaoItem.equipamento))
        .where(SolicitacaoTermo.id == termo_id)
    )
    if not termo:
        raise HTTPException(status_code=404, detail="Termo não encontrado.")

    ids_devolucao = set(payload.equipamento_ids)
    agora = datetime.now(timezone.utc)
    for item in termo.itens:
        if item.equipamento_id in ids_devolucao and not item.devolvido:
            item.devolvido = True
            item.data_devolucao = agora
            item.observacao_devolucao = (payload.observacao or "").strip()
            if item.equipamento:
                item.equipamento.status = "disponivel"
                item.equipamento.local = item.equipamento.local_padrao

    todos_devolvidos = all(i.devolvido for i in termo.itens)
    termo.status_termo = "devolvido" if todos_devolvidos else "devolvido_parcial"
    db.commit()
    db.refresh(termo)
    return _serialize_termo(termo)
