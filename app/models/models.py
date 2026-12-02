import uuid
from datetime import date, datetime
from sqlalchemy import Column, String, Text, Boolean, Integer, Date, DateTime, ForeignKey, DECIMAL, CHAR, UniqueConstraint, JSON
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.core.database import Base


class Escola(Base):
    __tablename__ = "escolas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nome = Column(String(255), nullable=False)
    endereco = Column(Text)
    telefone = Column(String(20))
    email = Column(String(255))
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    usuarios = relationship("Usuario", back_populates="escola")
    turmas = relationship("Turma", back_populates="escola")
    disciplinas = relationship("Disciplina", back_populates="escola")
    professores = relationship("Professor", back_populates="escola")


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nome = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    senha_hash = Column(String(255), nullable=False)
    tipo = Column(String(20), nullable=False)
    escola_id = Column(UUID(as_uuid=True), ForeignKey("escolas.id", ondelete="SET NULL"))
    ativo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    escola = relationship("Escola", back_populates="usuarios")
    professor_profile = relationship("Professor", back_populates="usuario", uselist=False)
    respostas = relationship("Resposta", back_populates="aluno")
    matriculas = relationship("Matricula", back_populates="aluno")

    @property
    def senha(self):
        raise AttributeError("senha não é legível")

    @senha.setter
    def senha(self, value):
        self._plain_password = value


class Disciplina(Base):
    __tablename__ = "disciplinas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nome = Column(String(100), nullable=False)
    codigo = Column(String(20), unique=True)
    escola_id = Column(UUID(as_uuid=True), ForeignKey("escolas.id", ondelete="CASCADE"))
    ativo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    escola = relationship("Escola", back_populates="disciplinas")
    provas = relationship("Prova", back_populates="disciplina")


class Professor(Base):
    __tablename__ = "professores"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usuario_id = Column(UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, unique=True)
    escola_id = Column(UUID(as_uuid=True), ForeignKey("escolas.id", ondelete="CASCADE"))
    formacao = Column(Text)
    especialidade = Column(Text)
    ativo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    usuario = relationship("Usuario", back_populates="professor_profile")
    escola = relationship("Escola", back_populates="professores")
    turmas = relationship("Turma", back_populates="professor")
    provas = relationship("Prova", back_populates="professor")


class MapaGDrive(Base):
    __tablename__ = "mapa_gdrive"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    professor_id = Column(UUID(as_uuid=True), ForeignKey("professores.id", ondelete="CASCADE"), nullable=False)
    alias_professor = Column(String(255), nullable=False, index=True)
    estrutura = Column(JSONB, nullable=False)
    ativo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    professor = relationship("Professor", backref="mapa_gdrive")


class PainelConfiguracao(Base):
    __tablename__ = "painel_configuracoes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    escola_id = Column(UUID(as_uuid=True), ForeignKey("escolas.id", ondelete="CASCADE"), nullable=False, unique=True)
    nome = Column(String(255), nullable=False)
    intervalo_sincronizacao_minutos = Column(Integer, nullable=False, default=15)
    ativo = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    escola = relationship("Escola", backref="painel_configuracao")
    fontes_grade = relationship("FonteGrade", back_populates="configuracao", cascade="all, delete-orphan")
    plataformas = relationship("Plataforma", back_populates="configuracao", cascade="all, delete-orphan")
    mensagens = relationship("MensagemPainel", back_populates="configuracao", cascade="all, delete-orphan")
    importacoes = relationship("ImportacaoGrade", back_populates="configuracao", cascade="all, delete-orphan")
    horarios = relationship("HorarioAula", back_populates="configuracao", cascade="all, delete-orphan")


class FonteGrade(Base):
    __tablename__ = "fontes_grade"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    configuracao_id = Column(UUID(as_uuid=True), ForeignKey("painel_configuracoes.id", ondelete="CASCADE"), nullable=False)
    nome = Column(String(255), nullable=False)
    turno = Column(String(20), nullable=True)
    url_google_drive = Column(Text, nullable=False)
    ativo = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    configuracao = relationship("PainelConfiguracao", back_populates="fontes_grade")
    importacoes = relationship("ImportacaoGrade", back_populates="fonte")


class Sala(Base):
    __tablename__ = "salas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    escola_id = Column(UUID(as_uuid=True), ForeignKey("escolas.id", ondelete="CASCADE"), nullable=False)
    nome = Column(String(100), nullable=False)
    codigo = Column(String(50), nullable=True)
    ativo = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    escola = relationship("Escola", backref="salas")
    horarios = relationship("HorarioAula", back_populates="sala")

    __table_args__ = (UniqueConstraint("escola_id", "nome", name="uq_sala_escola_nome"),)


class Plataforma(Base):
    __tablename__ = "plataformas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    configuracao_id = Column(UUID(as_uuid=True), ForeignKey("painel_configuracoes.id", ondelete="CASCADE"), nullable=False)
    ordem = Column(Integer, nullable=False)
    nome = Column(String(100), nullable=False)
    tipo = Column(String(30), nullable=False, default="link")
    url = Column(Text, nullable=True)
    conteudo = Column(Text, nullable=True)
    ativo = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    configuracao = relationship("PainelConfiguracao", back_populates="plataformas")

    __table_args__ = (UniqueConstraint("configuracao_id", "ordem", name="uq_plataforma_config_ordem"),)


class MensagemPainel(Base):
    __tablename__ = "mensagens_painel"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    configuracao_id = Column(UUID(as_uuid=True), ForeignKey("painel_configuracoes.id", ondelete="CASCADE"), nullable=False)
    titulo = Column(String(255), nullable=False)
    conteudo = Column(Text, nullable=False)
    prioridade = Column(Integer, nullable=False, default=0)
    inicia_em = Column(DateTime(timezone=True), nullable=True)
    termina_em = Column(DateTime(timezone=True), nullable=True)
    ativo = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    configuracao = relationship("PainelConfiguracao", back_populates="mensagens")


class ImportacaoGrade(Base):
    __tablename__ = "importacoes_grade"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    configuracao_id = Column(UUID(as_uuid=True), ForeignKey("painel_configuracoes.id", ondelete="CASCADE"), nullable=False)
    fonte_id = Column(UUID(as_uuid=True), ForeignKey("fontes_grade.id", ondelete="SET NULL"), nullable=True)
    url_origem = Column(Text, nullable=False)
    status = Column(String(20), nullable=False, default="pendente")
    hash_arquivo = Column(String(128), nullable=True)
    detalhes = Column(JSONB, nullable=True)
    erro = Column(Text, nullable=True)
    iniciado_em = Column(DateTime(timezone=True), nullable=True)
    concluido_em = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    configuracao = relationship("PainelConfiguracao", back_populates="importacoes")
    fonte = relationship("FonteGrade", back_populates="importacoes")
    horarios = relationship("HorarioAula", back_populates="importacao")


class HorarioAula(Base):
    __tablename__ = "horarios_aula"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    configuracao_id = Column(UUID(as_uuid=True), ForeignKey("painel_configuracoes.id", ondelete="CASCADE"), nullable=False)
    importacao_id = Column(UUID(as_uuid=True), ForeignKey("importacoes_grade.id", ondelete="SET NULL"), nullable=True)
    turma_id = Column(UUID(as_uuid=True), ForeignKey("turmas.id", ondelete="CASCADE"), nullable=False)
    disciplina_id = Column(UUID(as_uuid=True), ForeignKey("disciplinas.id", ondelete="SET NULL"), nullable=True)
    professor_id = Column(UUID(as_uuid=True), ForeignKey("professores.id", ondelete="SET NULL"), nullable=True)
    sala_id = Column(UUID(as_uuid=True), ForeignKey("salas.id", ondelete="SET NULL"), nullable=True)
    dia_semana = Column(Integer, nullable=False)
    turno = Column(String(20), nullable=False)
    hora_inicio = Column(String(5), nullable=False)
    hora_fim = Column(String(5), nullable=False)
    disciplina_codigo_original = Column(String(20), nullable=True)
    ativo = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    configuracao = relationship("PainelConfiguracao", back_populates="horarios")
    importacao = relationship("ImportacaoGrade", back_populates="horarios")
    turma = relationship("Turma", backref="horarios_aula")
    disciplina = relationship("Disciplina", backref="horarios_aula")
    professor = relationship("Professor", backref="horarios_aula")
    sala = relationship("Sala", back_populates="horarios")

    __table_args__ = (UniqueConstraint("configuracao_id", "turma_id", "dia_semana", "hora_inicio", name="uq_horario_turma_dia_inicio"),)


class Turma(Base):
    __tablename__ = "turmas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nome = Column(String(100), nullable=False)
    serie = Column(String(50))
    turno = Column(String(20))
    escola_id = Column(UUID(as_uuid=True), ForeignKey("escolas.id", ondelete="CASCADE"))
    professor_id = Column(UUID(as_uuid=True), ForeignKey("professores.id", ondelete="SET NULL"))
    ativo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    escola = relationship("Escola", back_populates="turmas")
    professor = relationship("Professor", back_populates="turmas")
    matriculas = relationship("Matricula", back_populates="turma")
    provas_turmas = relationship("ProvaTurma", back_populates="turma")


class Matricula(Base):
    __tablename__ = "matriculas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    aluno_id = Column(UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="CASCADE"))
    turma_id = Column(UUID(as_uuid=True), ForeignKey("turmas.id", ondelete="CASCADE"))
    data_matricula = Column(Date, default=date.today)
    ativo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("aluno_id", "turma_id"),)

    aluno = relationship("Usuario", back_populates="matriculas")
    turma = relationship("Turma", back_populates="matriculas")


class Prova(Base):
    __tablename__ = "provas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    titulo = Column(String(255), nullable=False)
    descricao = Column(Text)
    disciplina_id = Column(UUID(as_uuid=True), ForeignKey("disciplinas.id", ondelete="SET NULL"))
    professor_id = Column(UUID(as_uuid=True), ForeignKey("professores.id", ondelete="SET NULL"))
    data_aplicacao = Column(Date)
    duracao_minutos = Column(Integer)
    peso = Column(DECIMAL(5, 2), default=1.0)
    ativo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    disciplina = relationship("Disciplina", back_populates="provas")
    professor = relationship("Professor", back_populates="provas")
    questoes = relationship("Questao", back_populates="prova", order_by="Questao.ordem")
    provas_turmas = relationship("ProvaTurma", back_populates="prova")


class ProvaTurma(Base):
    __tablename__ = "provas_turmas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    prova_id = Column(UUID(as_uuid=True), ForeignKey("provas.id", ondelete="CASCADE"))
    turma_id = Column(UUID(as_uuid=True), ForeignKey("turmas.id", ondelete="CASCADE"))
    data_agendada = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("prova_id", "turma_id"),)

    prova = relationship("Prova", back_populates="provas_turmas")
    turma = relationship("Turma", back_populates="provas_turmas")


class Questao(Base):
    __tablename__ = "questoes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    prova_id = Column(UUID(as_uuid=True), ForeignKey("provas.id", ondelete="CASCADE"))
    enunciado = Column(Text, nullable=False)
    tipo = Column(String(20), nullable=False)
    pontos = Column(DECIMAL(5, 2), default=1.0)
    ordem = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    prova = relationship("Prova", back_populates="questoes")
    alternativas = relationship("Alternativa", back_populates="questao", order_by="Alternativa.letra")
    respostas = relationship("Resposta", back_populates="questao")


class Alternativa(Base):
    __tablename__ = "alternativas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    questao_id = Column(UUID(as_uuid=True), ForeignKey("questoes.id", ondelete="CASCADE"))
    texto = Column(Text, nullable=False)
    correta = Column(Boolean, default=False)
    letra = Column(CHAR(1), nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    questao = relationship("Questao", back_populates="alternativas")
    respostas = relationship("Resposta", back_populates="alternativa")


class Resposta(Base):
    __tablename__ = "respostas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    questao_id = Column(UUID(as_uuid=True), ForeignKey("questoes.id", ondelete="CASCADE"))
    aluno_id = Column(UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="CASCADE"))
    alternativa_id = Column(UUID(as_uuid=True), ForeignKey("alternativas.id", ondelete="SET NULL"))
    texto_dissertativo = Column(Text)
    nota = Column(DECIMAL(5, 2))
    corrigida = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    questao = relationship("Questao", back_populates="respostas")
    aluno = relationship("Usuario", back_populates="respostas")
    alternativa = relationship("Alternativa", back_populates="respostas")



class ConfiguracaoImportacaoHorarios(Base):
    __tablename__ = "configuracoes_importacao_horarios"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    escola_id = Column(UUID(as_uuid=True), ForeignKey("escolas.id", ondelete="CASCADE"), unique=True)
    tipo_importacao = Column(String(50), nullable=False)
    fonte_dados = Column(Text)
    mapeamento_dias = Column(JSON)
    ativo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    escola = relationship("Escola")


class HorarioAulaExtrator(Base):
    __tablename__ = "horarios_aulas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    escola_id = Column(UUID(as_uuid=True), ForeignKey("escolas.id", ondelete="CASCADE"))
    dia_semana = Column(String(20), nullable=False)
    horario = Column(String(20), nullable=False)
    turma = Column(String(50), nullable=False)
    disciplina = Column(String(100))
    professor = Column(String(100))
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    escola = relationship("Escola")

class MaterialDidatico(Base):
    __tablename__ = "materiais_didaticos"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    ano_referencia = Column(Integer, nullable=False)
    bimestre = Column(Integer, nullable=False)
    serie = Column(String(10), nullable=False)
    componente = Column(String(50), nullable=False)
    
    cod_cronograma = Column(Integer, nullable=False)
    id_cronograma = Column(Integer, nullable=False)
    titulo = Column(String(255))
    referencia_id = Column(Integer)
    tipo = Column(String(100))
    ordenacao = Column(Integer)
    semana = Column(Integer)
    aulas_com_tarefa = Column(Boolean)
    link_url_youtube = Column(Text, nullable=True)
    exibir_municipio = Column(Boolean)
    
    arquivos = Column(JSONB) 
    
    array_links_youtube = Column(Text)
    
    id_aula = Column(String(20), nullable=False, index=True)


class AcervoDigital(Base):
    __tablename__ = "acervo_digital"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    arquivo_id = Column(String(255), unique=True, nullable=False, index=True)
    titulo = Column(String(255), nullable=False)
    descricao = Column(Text)
    tipo_arquivo = Column(String(100))
    link_google_drive = Column(Text)
    link_download_python = Column(Text)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


import uuid
from datetime import datetime

from sqlalchemy import (
    Column,
    String,
    Integer,
    Text,
    DateTime,
    UniqueConstraint
)

from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.core.database import Base


class AprendizagemEssencial(Base):
    __tablename__ = "aprendizagens_essenciais"

    # =====================================================
    # Chave Técnica
    # =====================================================

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # =====================================================
    # Contexto Pedagógico
    # =====================================================

    ano_referencia = Column(
        Integer,
        nullable=False,
        index=True
    )

    etapa = Column(
        String(20),
        nullable=False,
        index=True
    )  # EFAI | EFAF

    componente = Column(
        String(50),
        nullable=False,
        index=True
    )  # Matemática | Língua Portuguesa ...

    ano = Column(
        Integer,
        nullable=False,
        index=True
    )  # 1..9

    # =====================================================
    # Identificação da AE
    # =====================================================

    id_ae = Column(
        String(20),
        nullable=False,
        unique=True,
        index=True
    )  # EF01MAAE1

    prefixo = Column(
        String(10),
        nullable=False,
        index=True
    )  # EF01MA

    codigo_ae = Column(
        String(10),
        nullable=False
    )  # AE1

    descricao = Column(
        Text,
        nullable=False
    )

    # =====================================================
    # BNCC
    # =====================================================

    habilidade_priorizada = Column(
        String(20),
        nullable=False,
        index=True
    )  # EF01MA14

    habilidades_relacionadas = Column(
        JSONB,
        nullable=True
    )

    conhecimentos_previos = Column(
        JSONB,
        nullable=True
    )

    # =====================================================
    # Avaliações Externas
    # =====================================================

    prova_paulista = Column(
        JSONB,
        nullable=True
    )

    saresp = Column(
        JSONB,
        nullable=True
    )

    # =====================================================
    # Para desenvolver a aprendizagem
    # =====================================================

    desenvolvimento_aprendizagem = Column(
        JSONB,
        nullable=True
    )

    # =====================================================
    # Auditoria
    # =====================================================

    created_at = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "ano_referencia",
            "id_ae",
            name="uq_aprendizagem_essencial"
        ),
    )


class EscopoSequencia(Base):
    __tablename__ = "escopo_sequencia"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    ano_referencia = Column(
        Integer,
        nullable=False,
        index=True
    )

    etapa = Column(
        String(20),
        nullable=False,
        index=True
    )

    componente = Column(
        String(50),
        nullable=False,
        index=True
    )

    ano = Column(
        Integer,
        nullable=False,
        index=True
    )

    bimestre = Column(
        Integer,
        nullable=True,
        index=True
    )  # 1..4

    id_ae = Column(
        String(20),
        nullable=False,
        index=True
    )

    prefixo_ae = Column(
        String(10),
        nullable=False,
        index=True
    )

    id_aula = Column(
        String(30),
        nullable=False,
        index=True
    )

    aula = Column(
        String(20),
        nullable=True
    )

    conteudo = Column(
        Text,
        nullable=True
    )

    objetivos_aprendizagem = Column(
        Text,
        nullable=True
    )

    habilidades = Column(
        JSONB,
        nullable=True
    )

    aprendizagem_essencial = Column(
        JSONB,
        nullable=True
    )

    pagina_pdf = Column(
        Integer,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "ano_referencia",
            "id_aula",
            "aula",
            "pagina_pdf",
            name="uq_escopo_sequencia"
        ),
    )





# ==============================================================================
# MÓDULO DE INVENTÁRIO, AUDITORIA DIÁRIA E TERMOS ONLINE
# ==============================================================================

class Equipamento(Base):
    __tablename__ = "equipamentos"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    escola_id = Column(UUID(as_uuid=True), ForeignKey("escolas.id", ondelete="CASCADE"), nullable=False, index=True)
    sn = Column(String(120), nullable=False, index=True)
    numero = Column(String(50), nullable=True)
    tipo = Column(String(120), nullable=False, default="Equipamento")
    nota_fiscal = Column(String(100), nullable=True)
    curso = Column(String(150), nullable=True)
    local = Column(String(150), nullable=False, default="")
    local_padrao = Column(String(150), nullable=False, default="")
    alunos_responsaveis = Column(JSONB, nullable=False, default=lambda: {"manha": None, "tarde": None, "noite": None})
    user_auditor = Column(String(150), nullable=True)
    auditar_diario = Column(Boolean, nullable=False, default=True)
    status = Column(String(30), nullable=False, default="disponivel", index=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    escola = relationship("Escola")
    solicitacao_itens = relationship("SolicitacaoItem", back_populates="equipamento", cascade="all, delete-orphan")
    auditoria_itens = relationship("AuditoriaItem", back_populates="equipamento", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("escola_id", "sn", name="uq_equipamentos_escola_sn"),
    )


class SolicitacaoTermo(Base):
    __tablename__ = "solicitacoes_termo"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    escola_id = Column(UUID(as_uuid=True), ForeignKey("escolas.id", ondelete="CASCADE"), nullable=False, index=True)
    protocolo = Column(String(50), unique=True, nullable=False, index=True)
    token_assinatura = Column(String(120), unique=True, nullable=False, index=True)
    finalidade = Column(String(60), nullable=False)
    descricao_uso = Column(Text, nullable=True)
    local_destino = Column(String(150), nullable=False)
    responsavel_nome = Column(String(200), nullable=False)
    responsavel_email = Column(String(255), nullable=False)
    data_retirada = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    data_prevista_devolucao = Column(DateTime(timezone=True), nullable=True)
    status_termo = Column(String(40), nullable=False, default="aguardando_assinatura", index=True)
    assinatura_email = Column(String(255), nullable=True)
    assinatura_nome = Column(String(200), nullable=True)
    assinatura_google_sub = Column(String(120), nullable=True)
    assinatura_data = Column(DateTime(timezone=True), nullable=True)
    assinatura_ip = Column(String(64), nullable=True)
    termo_hash_sha256 = Column(String(128), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    escola = relationship("Escola")
    itens = relationship("SolicitacaoItem", back_populates="solicitacao", cascade="all, delete-orphan")


class SolicitacaoItem(Base):
    __tablename__ = "solicitacao_itens"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    solicitacao_id = Column(UUID(as_uuid=True), ForeignKey("solicitacoes_termo.id", ondelete="CASCADE"), nullable=False, index=True)
    equipamento_id = Column(UUID(as_uuid=True), ForeignKey("equipamentos.id", ondelete="CASCADE"), nullable=False, index=True)
    devolvido = Column(Boolean, nullable=False, default=False)
    data_devolucao = Column(DateTime(timezone=True), nullable=True)
    observacao_devolucao = Column(Text, nullable=True)

    solicitacao = relationship("SolicitacaoTermo", back_populates="itens")
    equipamento = relationship("Equipamento", back_populates="solicitacao_itens")


class Auditoria(Base):
    __tablename__ = "auditorias"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    escola_id = Column(UUID(as_uuid=True), ForeignKey("escolas.id", ondelete="CASCADE"), nullable=False, index=True)
    data_auditoria = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    auditor_nome = Column(String(200), nullable=False, default="Auditor")
    auditor_email = Column(String(255), nullable=True)
    filtro_local = Column(String(150), nullable=False, default="Todos")
    filtro_tipo = Column(String(150), nullable=False, default="Todos")
    status = Column(String(40), nullable=False, default="em_andamento", index=True)
    finalizada_em = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    escola = relationship("Escola")
    itens = relationship("AuditoriaItem", back_populates="auditoria", cascade="all, delete-orphan")
    ocorrencias = relationship("TermoOcorrencia", back_populates="auditoria")


class AuditoriaItem(Base):
    __tablename__ = "auditoria_itens"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    auditoria_id = Column(UUID(as_uuid=True), ForeignKey("auditorias.id", ondelete="CASCADE"), nullable=False, index=True)
    equipamento_id = Column(UUID(as_uuid=True), ForeignKey("equipamentos.id", ondelete="CASCADE"), nullable=False, index=True)
    status_conferencia = Column(String(30), nullable=False, default="pendente", index=True)
    conferido_em = Column(DateTime(timezone=True), nullable=True)
    solicitacao_id = Column(UUID(as_uuid=True), ForeignKey("solicitacoes_termo.id", ondelete="SET NULL"), nullable=True)

    auditoria = relationship("Auditoria", back_populates="itens")
    equipamento = relationship("Equipamento", back_populates="auditoria_itens")
    solicitacao = relationship("SolicitacaoTermo")


class TermoOcorrencia(Base):
    __tablename__ = "termos_ocorrencia"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    escola_id = Column(UUID(as_uuid=True), ForeignKey("escolas.id", ondelete="CASCADE"), nullable=False, index=True)
    auditoria_id = Column(UUID(as_uuid=True), ForeignKey("auditorias.id", ondelete="SET NULL"), nullable=True, index=True)
    protocolo = Column(String(50), unique=True, nullable=False, index=True)
    tipo_ocorrencia = Column(String(50), nullable=False, default="ausencia_auditoria")
    data_ocorrencia = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    auditor_nome = Column(String(200), nullable=False, default="Auditor")
    local_auditado = Column(String(150), nullable=False, default="Todos")
    tipo_auditado = Column(String(150), nullable=False, default="Todos")
    equipamentos_ausentes = Column(JSONB, nullable=False, default=list)
    observacao = Column(Text, nullable=True)
    status = Column(String(30), nullable=False, default="aberto", index=True)
    numero_bo = Column(String(100), nullable=True, default="")
    numero_patrimonio = Column(String(100), nullable=True, default="")
    resolucao_tipo = Column(String(80), nullable=True, default="")
    resolucao_observacao = Column(Text, nullable=True, default="")
    resolvido_por = Column(String(200), nullable=True, default="")
    resolvido_em = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    escola = relationship("Escola")
    auditoria = relationship("Auditoria", back_populates="ocorrencias")
