const SIGLAS = ["dom", "seg", "ter", "qua", "qui", "sex", "sab"];

const estado = {
  loja: null,
  inicio: null,
  fim: null,
  cobertura: {},
  colaboradores: [],
  trabalham: new Map(),
  pontos: [],
  feriados: new Set(),
  alterado: false,
};

class ErroApi extends Error {
  constructor(codigo, detalhe) {
    super(`${codigo}: ${detalhe}`);
    this.codigo = codigo;
  }
}

async function api(metodo, rota, corpo) {
  const opcoes = { method: metodo, headers: {} };
  if (corpo !== undefined) {
    opcoes.headers["Content-Type"] = "application/json";
    opcoes.body = JSON.stringify(corpo);
  }
  const resposta = await fetch(rota, opcoes);
  const texto = await resposta.text();
  let conteudo = null;
  if (texto) {
    try {
      conteudo = JSON.parse(texto);
    } catch {
      throw new ErroApi("RESPOSTA_INVALIDA", `resposta não é JSON (HTTP ${resposta.status})`);
    }
  }
  if (!resposta.ok) {
    const erro = (conteudo && conteudo.error) || {};
    throw new ErroApi(erro.code || "ERRO", erro.detail || `HTTP ${resposta.status}`);
  }
  return conteudo ? conteudo.data : null;
}

function datas() {
  const lista = [];
  const fim = new Date(`${estado.fim}T00:00:00Z`);
  for (
    let dia = new Date(`${estado.inicio}T00:00:00Z`);
    dia <= fim;
    dia.setUTCDate(dia.getUTCDate() + 1)
  ) {
    lista.push(new Date(dia));
  }
  return lista;
}

const iso = (dia) => dia.toISOString().slice(0, 10);
const sigla = (dataIso) => SIGLAS[new Date(`${dataIso}T00:00:00Z`).getUTCDay()];
const diaMes = (dataIso) => {
  const [, mes, dia] = dataIso.split("-");
  return `${dia}/${mes}`;
};

function avisar(mensagem, erro = true) {
  const caixa = document.getElementById("aviso");
  caixa.textContent = mensagem;
  caixa.classList.toggle("oculto", !mensagem);
  caixa.classList.toggle("erro", Boolean(mensagem) && erro);
}

function escalaAtual() {
  return {
    loja: estado.loja.id,
    inicio: estado.inicio,
    fim: estado.fim,
    trabalham: Object.fromEntries(
      [...estado.trabalham.entries()]
        .map(([dia, ids]) => [dia, [...ids].sort()])
        .sort(([a], [b]) => a.localeCompare(b))
    ),
  };
}

function desenharColaboradores() {
  const corpo = document.querySelector("#tabela-colaboradores tbody");
  corpo.textContent = "";
  for (const colaborador of estado.colaboradores) {
    const linha = document.createElement("tr");
    const valores = [
      colaborador.id,
      colaborador.nome,
      colaborador.cargo,
      diaMes(colaborador.data_admissao),
      colaborador.data_desligamento ? diaMes(colaborador.data_desligamento) : "—",
      // A semana tem 7 dias: quem trabalha N folga 7-N. Fixar "x2" mostraria 4x2 para o
      // Otávio, que é 4x3.
      `${colaborador.dias_trabalho_semana}x${7 - colaborador.dias_trabalho_semana}`,
    ];
    for (const valor of valores) {
      const celula = document.createElement("td");
      celula.textContent = valor;
      linha.appendChild(celula);
    }
    const acoes = document.createElement("td");
    const botaoAlterar = document.createElement("button");
    botaoAlterar.type = "button";
    botaoAlterar.className = "secundario";
    botaoAlterar.textContent = "Alterar";
    botaoAlterar.addEventListener("click", () => alterar(colaborador));
    const botaoDesligar = document.createElement("button");
    botaoDesligar.type = "button";
    botaoDesligar.className = "secundario";
    botaoDesligar.textContent = "Desligar";
    botaoDesligar.addEventListener("click", () => desligar(colaborador));
    acoes.append(botaoAlterar, botaoDesligar);
    linha.appendChild(acoes);
    corpo.appendChild(linha);
  }
}

function cabecalhoDaGrade(dias) {
  const linha = document.createElement("tr");
  const canto = document.createElement("th");
  canto.className = "colaborador";
  canto.textContent = "Colaborador";
  linha.appendChild(canto);
  for (const dia of dias) {
    const chave = iso(dia);
    const th = document.createElement("th");
    th.dataset.dia = chave;
    th.className = "dia";
    if (dia.getUTCDay() === 0 || dia.getUTCDay() === 6) th.classList.add("fim-de-semana");
    if (estado.feriados.has(chave)) th.classList.add("feriado");
    const numero = document.createElement("span");
    numero.className = "numero";
    numero.textContent = String(dia.getUTCDate());
    const siglaDoDia = document.createElement("span");
    siglaDoDia.className = "sigla";
    siglaDoDia.textContent = SIGLAS[dia.getUTCDay()];
    th.append(numero, siglaDoDia);
    linha.appendChild(th);
  }
  const thead = document.createElement("thead");
  thead.appendChild(linha);
  return thead;
}

function corpoDaGrade(dias) {
  const corpo = document.createElement("tbody");
  for (const colaborador of estado.colaboradores) {
    const linha = document.createElement("tr");
    linha.dataset.colaborador = colaborador.id;
    const nome = document.createElement("th");
    nome.className = "colaborador";
    nome.textContent = colaborador.nome;
    linha.appendChild(nome);
    for (const dia of dias) {
      const chave = iso(dia);
      const celula = document.createElement("td");
      const botao = document.createElement("button");
      botao.type = "button";
      botao.className = "celula";
      botao.dataset.dia = chave;
      botao.dataset.colaborador = colaborador.id;
      botao.addEventListener("click", () => alternar(chave, colaborador.id));
      celula.appendChild(botao);
      linha.appendChild(celula);
    }
    corpo.appendChild(linha);
  }
  return corpo;
}

function rodapeDaGrade(dias) {
  const linha = document.createElement("tr");
  const rotulo = document.createElement("th");
  rotulo.className = "colaborador";
  rotulo.textContent = "Escalados / mínimo";
  linha.appendChild(rotulo);
  for (const dia of dias) {
    const th = document.createElement("th");
    th.dataset.dia = iso(dia);
    linha.appendChild(th);
  }
  const rodape = document.createElement("tfoot");
  rodape.appendChild(linha);
  return rodape;
}

function desenharGrade() {
  const tabela = document.getElementById("tabela-escala");
  const dias = datas();
  tabela.textContent = "";
  tabela.append(cabecalhoDaGrade(dias), corpoDaGrade(dias), rodapeDaGrade(dias));
  pintar();
}

function alternar(dia, colaborador) {
  if (estado.feriados.has(dia)) return;
  const conjunto = estado.trabalham.get(dia) || new Set();
  if (conjunto.has(colaborador)) conjunto.delete(colaborador);
  else conjunto.add(colaborador);
  if (conjunto.size === 0) estado.trabalham.delete(dia);
  else estado.trabalham.set(dia, conjunto);
  estado.pontos = [];
  estado.alterado = true;
  pintar();
}

function pintar() {
  for (const botao of document.querySelectorAll("button.celula")) {
    const trabalha = (estado.trabalham.get(botao.dataset.dia) || new Set()).has(
      botao.dataset.colaborador
    );
    botao.classList.toggle("trabalha", trabalha);
    botao.setAttribute("aria-pressed", String(trabalha));
    botao.title = `${botao.dataset.colaborador} em ${diaMes(botao.dataset.dia)}: ${
      trabalha ? "trabalha" : "folga"
    }`;
  }
  pintarCobertura();
  desenharPontos();
}

function pintarCobertura() {
  for (const th of document.querySelectorAll("#tabela-escala th.dia")) {
    const dia = th.dataset.dia;
    const total = (estado.trabalham.get(dia) || new Set()).size;
    const feriado = estado.feriados.has(dia);
    const minimo = feriado ? 0 : estado.cobertura[sigla(dia)] ?? 0;
    th.title = `${total} de ${minimo} pessoas (mínimo de ${sigla(dia)})`;
    const rodape = document.querySelector(`#tabela-escala tfoot th[data-dia="${dia}"]`);
    if (rodape) {
      rodape.textContent = feriado ? "—" : `${total}/${minimo}`;
      rodape.classList.toggle("abaixo", !feriado && total < minimo);
    }
  }
}

function marcarPontos() {
  for (const elemento of document.querySelectorAll(".marcado")) {
    elemento.classList.remove("marcado");
  }
  for (const ponto of estado.pontos) {
    if (ponto.data && ponto.colaborador) {
      const celula = document.querySelector(
        `button.celula[data-dia="${ponto.data}"][data-colaborador="${ponto.colaborador}"]`
      );
      if (celula) celula.classList.add("marcado");
    } else if (ponto.data) {
      const cabecalho = document.querySelector(`th.dia[data-dia="${ponto.data}"]`);
      if (cabecalho) cabecalho.classList.add("marcado");
    } else if (ponto.colaborador) {
      const linha = document.querySelector(
        `tr[data-colaborador="${ponto.colaborador}"] > th.colaborador`
      );
      if (linha) linha.classList.add("marcado");
    }
  }
}

function desenharPontos() {
  marcarPontos();
  const lista = document.getElementById("lista-pontos");
  const contador = document.getElementById("contador-pontos");
  lista.textContent = "";

  if (estado.pontos.length === 0) {
    const vazia = estado.trabalham.size === 0;
    contador.textContent = vazia ? "—" : estado.alterado ? "não verificado" : "nenhum";
    const item = document.createElement("li");
    item.className = "vazio";
    if (vazia) {
      item.textContent = "A grade está vazia. Clique em Gerar para receber a proposta.";
    } else if (estado.alterado) {
      item.textContent = "A escala foi alterada. Clique em Verificar para recalcular os pontos de atenção.";
    } else {
      item.textContent = "Nenhum ponto de atenção.";
    }
    lista.appendChild(item);
    return;
  }

  contador.textContent = String(estado.pontos.length);
  for (const ponto of estado.pontos) {
    const item = document.createElement("li");
    const tipo = document.createElement("strong");
    tipo.textContent = ponto.tipo;
    const quando = document.createElement("span");
    quando.className = "quando";
    quando.textContent = [
      ponto.data ? diaMes(ponto.data) : "no período",
      ponto.colaborador || "",
    ]
      .filter(Boolean)
      .join(" · ");
    const mensagem = document.createElement("p");
    mensagem.textContent = ponto.mensagem;
    item.append(tipo, quando, mensagem);
    lista.appendChild(item);
  }
}

async function carregarTudo() {
  const contexto = await api("GET", "/api/contexto");
  estado.loja = contexto.loja;
  estado.inicio = contexto.periodo.inicio;
  estado.fim = contexto.periodo.fim;
  estado.cobertura = contexto.cobertura;
  document.getElementById("subtitulo").textContent =
    `${estado.loja.nome} (${estado.loja.id}) · ` +
    `${diaMes(estado.inicio)} a ${diaMes(estado.fim)}`;

  estado.colaboradores = await api("GET", "/api/colaboradores");
  // A grade começa vazia, como uma folha em branco: quem preenche é o GERAR (ou o EDIT).
  // A escala publicada continua visível no painel dos funcionários.
  estado.trabalham = new Map();
}

async function salvar() {
  if (estado.trabalham.size === 0) {
    // Grade vazia gravaria uma escala sem ninguém, e o verificador acusaria cobertura em
    // todos os dias. Melhor parar aqui do que estragar a escala publicada.
    avisar("A grade está vazia. Clique em Gerar ou marque as células antes de salvar.");
    return;
  }
  try {
    await api("POST", "/api/escala", escalaAtual());
    estado.alterado = false;
    avisar("Escala salva em saida/escala.json.", false);
    desenharPontos();
  } catch (erro) {
    avisar(erro.message);
  }
}

async function gerar() {
  try {
    const proposta = await api("POST", "/api/escala/sugerir", {});
    estado.trabalham = new Map(
      Object.entries(proposta.trabalham || {}).map(([dia, ids]) => [dia, new Set(ids)])
    );
    estado.pontos = [];
    estado.alterado = false;
    avisar("Proposta gerada. Confira e clique em Salvar para gravar.", false);
    pintar();
  } catch (erro) {
    avisar(erro.message);
  }
}

async function enviarAlteracao(pessoa, mudancas) {
  const corpo = {
    id: pessoa.id,
    nome: pessoa.nome,
    cargo: pessoa.cargo,
    data_admissao: pessoa.data_admissao,
    data_desligamento: pessoa.data_desligamento,
    dias_trabalho_semana: pessoa.dias_trabalho_semana,
    ...mudancas,
  };
  try {
    await api("PUT", `/api/colaboradores/${pessoa.id}`, corpo);
    avisar("Colaborador atualizado.", false);
    estado.colaboradores = await api("GET", "/api/colaboradores");
    desenharColaboradores();
    desenharGrade();
  } catch (erro) {
    avisar(erro.message);
  }
}

function alterar(pessoa) {
  const nome = prompt("Nome", pessoa.nome);
  if (nome === null) return;
  const cargo = prompt("Cargo", pessoa.cargo);
  if (cargo === null) return;
  const carga = prompt("Dias por semana (1 a 6)", String(pessoa.dias_trabalho_semana));
  if (carga === null) return;
  enviarAlteracao(pessoa, { nome, cargo, dias_trabalho_semana: Number(carga) });
}

function desligar(pessoa) {
  const data = prompt("Último dia de trabalho (AAAA-MM-DD)", pessoa.data_desligamento || "2027-03-31");
  if (data === null) return;
  if (!confirm(`Desligar ${pessoa.nome} em ${data}?`)) return;
  enviarAlteracao(pessoa, { data_desligamento: data });
}

async function verificar() {
  try {
    estado.pontos = (await api("POST", "/api/escala/verificar", escalaAtual())) || [];
    estado.alterado = false;
    avisar("");
    pintar();
  } catch (erro) {
    avisar(erro.message);
  }
}

async function cadastrar(evento) {
  evento.preventDefault();
  const formulario = new FormData(evento.target);
  const dados = Object.fromEntries(formulario.entries());
  const marcados = formulario.getAll("dia");
  delete dados.dia;
  dados.dias_trabalho_semana = marcados.length || 5;
  try {
    await api("POST", "/api/colaboradores", dados);
    evento.target.reset();
    evento.target.classList.add("oculto");
    avisar("Colaborador cadastrado.", false);
    estado.colaboradores = await api("GET", "/api/colaboradores");
    desenharColaboradores();
    desenharGrade();
  } catch (erro) {
    avisar(erro.message);
  }
}

async function iniciar() {
  try {
    await carregarTudo();
    desenharColaboradores();
    desenharGrade();
  } catch (erro) {
    avisar(erro.message);
  }
}

document.getElementById("botao-form").addEventListener("click", () => {
  document.getElementById("form-colaborador").classList.toggle("oculto");
});
document.getElementById("form-colaborador").addEventListener("submit", cadastrar);
document.getElementById("botao-salvar").addEventListener("click", salvar);
document.getElementById("botao-verificar").addEventListener("click", verificar);
document.getElementById("botao-gerar").addEventListener("click", gerar);
document.getElementById("botao-continuar").addEventListener("click", () => {
  document.getElementById("etapa-1").classList.add("oculto");
  document.getElementById("etapa-2").classList.remove("oculto");
});

iniciar();
