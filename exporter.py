from datetime import datetime
from pathlib import Path
from typing import Dict, List
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

COLUNAS_PLANILHA = [
    ("codigo", "Código"),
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
    ("indicacao", "Indicação"),
]


def gerar_planilha(fichas: List[Dict[str, str]], pasta_saida: Path) -> Path:
    """Gera um arquivo .xlsx formatado com as fichas validadas."""
    pasta_saida.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    arquivo_saida = pasta_saida / f"fichas_processo_seletivo_{timestamp}.xlsx"

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Fichas"

    # Cabeçalho estilizado
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)

    for col_idx, (_, titulo) in enumerate(COLUNAS_PLANILHA, start=1):
        cell = ws.cell(row=1, column=col_idx, value=titulo)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Linhas de dados
    for row_idx, ficha in enumerate(fichas, start=2):
        for col_idx, (chave, _) in enumerate(COLUNAS_PLANILHA, start=1):
            valor = ficha.get(chave, "")
            cell = ws.cell(row=row_idx, column=col_idx, value=valor)
            cell.alignment = Alignment(vertical="center")

    # Ajuste automático de largura das colunas
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            val_str = str(cell.value or "")
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 45)

    wb.save(arquivo_saida)
    return arquivo_saida
