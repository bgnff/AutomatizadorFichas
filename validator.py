import re
from datetime import datetime
from typing import Dict, List, Tuple

CAMPOS_ORDEM = [
    ("codigo", "Código (N de cadastro)"),
    ("nome", "Nome"),
    ("idade", "Idade"),
    ("telefone", "Telefone"),
    ("bairro", "Bairro"),
    ("regiao", "Região"),
    ("caixa", "Caixa"),
    ("inscricao", "Inscrição"),
    ("escolaridade", "Escolaridade"),
    ("turno", "Turno"),
    ("sexo", "Sexo"),
    ("indicacao", "Indicação (Observação)"),
]

CAMPOS_OBRIGATORIOS = [
    "codigo",
    "nome",
    "idade",
    "telefone",
    "bairro",
    "regiao",
    "caixa",
    "inscricao",
    "escolaridade",
    "turno",
    "sexo",
]


def validar_ficha(dados: Dict[str, str]) -> Tuple[bool, List[str], Dict[str, str]]:
    """
    Valida os 12 campos de uma ficha digitalizada.
    Retorna (valido, lista_de_erros, dados_normalizados).
    """
    erros: List[str] = []
    normalizados = {k: (dados.get(k) or "").strip() for k, _ in CAMPOS_ORDEM}

    # Verifica campos obrigatórios (Indicação/Observação é opcional)
    for campo in CAMPOS_OBRIGATORIOS:
        if not normalizados[campo]:
            label = dict(CAMPOS_ORDEM)[campo]
            erros.append(f"Campo obrigatório vazio: {label}")

    # Validação de Idade
    if normalizados["idade"]:
        digits = re.sub(r"\D", "", normalizados["idade"])
        if not digits or not (10 <= int(digits) <= 99):
            erros.append("Idade deve ser um número entre 10 e 99.")
        else:
            normalizados["idade"] = digits

    # Validação de Telefone
    if normalizados["telefone"]:
        tel_digits = re.sub(r"\D", "", normalizados["telefone"])
        if len(tel_digits) < 8:
            erros.append("Telefone inválido (mínimo 8 dígitos).")

    # Validação de Caixa (letra no topo central)
    if normalizados["caixa"]:
        caixa_limpa = normalizados["caixa"].upper()
        if not re.match(r"^[A-Z0-9]{1,3}$", caixa_limpa):
            erros.append("Caixa deve ser uma letra ou código curto (ex: A, B, C).")
        else:
            normalizados["caixa"] = caixa_limpa

    # Validação de Data de Inscrição
    if normalizados["inscricao"]:
        data_ok = False
        for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y"):
            try:
                dt = datetime.strptime(normalizados["inscricao"], fmt)
                normalizados["inscricao"] = dt.strftime("%d/%m/%Y")
                data_ok = True
                break
            except ValueError:
                continue
        if not data_ok:
            erros.append("Inscrição (data) deve estar no formato DD/MM/AAAA.")

    return len(erros) == 0, erros, normalizados
