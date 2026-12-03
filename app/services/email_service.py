import html
import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("uvicorn.error")

DEFAULT_TERMO_URL = "https://lab.inetz.com.br/cadastros/termo_assinatura.html"


def smtp_esta_configurado() -> bool:
    return bool(os.getenv("SMTP_USER") and os.getenv("SMTP_PASSWORD"))


def montar_link_termo(token_assinatura: str, url_base: Optional[str] = None) -> str:
    base = (url_base or os.getenv("TERMO_ASSINATURA_URL") or DEFAULT_TERMO_URL).strip()
    separador = "&" if "?" in base else "?"
    return f"{base}{separador}token={token_assinatura}"


def enviar_email_termo_assinatura(
    *,
    destinatario: str,
    responsavel_nome: str,
    escola_nome: str,
    protocolo: str,
    finalidade: str,
    local_destino: str,
    data_retirada: str,
    data_prevista_devolucao: str,
    itens: List[Dict[str, Any]],
    link_assinatura: str,
) -> Tuple[bool, str]:
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "").strip()
    if not smtp_user or not smtp_password:
        msg = "SMTP_USER / SMTP_PASSWORD não configurados no servidor."
        logger.warning(f"[Termo {protocolo}] E-mail não enviado: {msg}")
        return False, msg

    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_from = os.getenv("SMTP_FROM", smtp_user).strip()

    itens_html = "".join(
        f"<li><strong>#{html.escape(str(i.get('numero') or '-'))}</strong> &bull; "
        f"{html.escape(str(i.get('tipo') or 'Equipamento'))} "
        f"(<code>{html.escape(str(i.get('sn') or ''))}</code>)</li>"
        for i in itens
    )

    escola_esc = html.escape(escola_nome or "Unidade Escolar")
    resp_esc = html.escape(responsavel_nome or "Solicitante")
    prot_esc = html.escape(protocolo)
    fin_esc = html.escape(finalidade)
    dest_esc = html.escape(local_destino)
    link_esc = html.escape(link_assinatura)

    corpo_html = f"""
    <div style="font-family: Arial, Helvetica, sans-serif; color: #1e293b; max-width: 640px; margin: 0 auto; border: 1px solid #e2e8f0; border-radius: 10px; overflow: hidden;">
      <div style="background: #1e3a8a; color: #ffffff; padding: 18px 24px;">
        <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; opacity: 0.85;">ESCOLA DO FUTURO &bull; SEDUC SP</div>
        <div style="font-size: 15px; font-weight: 600; margin-top: 2px;">{escola_esc}</div>
        <h2 style="margin: 6px 0 0 0; font-size: 20px;">Termo de Responsabilidade de Equipamentos</h2>
      </div>
      <div style="padding: 22px 24px; line-height: 1.55; font-size: 14px;">
        <p style="margin-top: 0;">Olá, <strong>{resp_esc}</strong>,</p>
        <p>Foi emitido um Termo de Responsabilidade vinculado ao seu nome (protocolo <strong>{prot_esc}</strong>). Para liberar/confirmar a retirada, realize a assinatura digital com sua conta institucional Google SEDUC (<code>@prof.educacao.sp.gov.br</code> ou <code>@servidor.educacao.sp.gov.br</code>).</p>

        <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px 16px; margin: 16px 0;">
          <div><strong>Protocolo:</strong> {prot_esc}</div>
          <div><strong>Finalidade:</strong> {fin_esc}</div>
          <div><strong>Local de Destino:</strong> {dest_esc}</div>
          <div><strong>Retirada:</strong> {html.escape(data_retirada)}</div>
          <div><strong>Previsão de Devolução:</strong> {html.escape(data_prevista_devolucao)}</div>
        </div>

        <p style="margin-bottom: 6px;"><strong>Equipamentos vinculados ({len(itens)}):</strong></p>
        <ul style="margin-top: 4px; padding-left: 20px;">{itens_html}</ul>

        <div style="text-align: center; margin: 26px 0 18px 0;">
          <a href="{link_esc}" target="_blank" style="background: #2563eb; color: #ffffff; text-decoration: none; padding: 12px 24px; border-radius: 8px; font-weight: 700; display: inline-block;">
            Assinar Termo com Google SEDUC
          </a>
        </div>

        <p style="font-size: 12px; color: #64748b; word-break: break-all;">
          Caso o botão não funcione, copie e abra este link no navegador:<br>
          <a href="{link_esc}" style="color: #2563eb;">{link_esc}</a>
        </p>
      </div>
    </div>
    """

    corpo_texto = (
        f"ESCOLA DO FUTURO - SEDUC SP\n"
        f"{escola_nome or 'Unidade Escolar'}\n\n"
        f"Olá, {responsavel_nome}.\n"
        f"Termo de Responsabilidade {protocolo} ({finalidade} - {local_destino}).\n"
        f"Acesse o link abaixo para assinar com sua conta @prof ou @servidor:\n"
        f"{link_assinatura}\n"
    )

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"[{protocolo}] Assinatura de Termo de Equipamentos - {escola_nome or 'Escola do Futuro'}"
    msg["From"] = smtp_from
    msg["To"] = destinatario
    msg.attach(MIMEText(corpo_texto, "plain", "utf-8"))
    msg.attach(MIMEText(corpo_html, "html", "utf-8"))

    try:
        if smtp_port == 465:
            with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=15) as server:
                server.login(smtp_user, smtp_password)
                server.sendmail(smtp_from, [destinatario], msg.as_string())
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(smtp_user, smtp_password)
                server.sendmail(smtp_from, [destinatario], msg.as_string())
        logger.info(f"[Termo {protocolo}] E-mail de assinatura enviado para {destinatario}")
        return True, f"E-mail enviado para {destinatario}."
    except Exception as exc:
        logger.error(f"[Termo {protocolo}] Falha ao enviar e-mail para {destinatario}: {exc}")
        return False, f"Falha ao enviar e-mail: {exc}"
