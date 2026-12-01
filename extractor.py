import base64
import json
import os
import re
import shutil
import subprocess
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional

EXTENSOES_IMAGEM = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}
EXTENSOES_SUPORTADAS = EXTENSOES_IMAGEM | {".txt"}


def _extrair_por_regex(texto: str) -> Dict[str, str]:
    """Extrai os 12 campos de um texto OCR usando padrões comuns."""
    padroes = {
        "codigo": r"(?:c[oó]digo|n[º°]?\s*de\s*cadastro|cadastro)\s*[:\-]?\s*([^\n\r]+)",
        "nome": r"(?:nome)\s*[:\-]?\s*([^\n\r]+)",
        "idade": r"(?:idade)\s*[:\-]?\s*([^\n\r]+)",
        "telefone": r"(?:telefone|tel|celular|whatsapp)\s*[:\-]?\s*([^\n\r]+)",
        "bairro": r"(?:bairro)\s*[:\-]?\s*([^\n\r]+)",
        "regiao": r"(?:regi[aã]o)\s*[:\-]?\s*([^\n\r]+)",
        "caixa": r"(?:caixa)\s*[:\-]?\s*([A-Za-z0-9]{1,3})\b",
        "inscricao": r"(?:inscri[cç][aã]o|data)\s*[:\-]?\s*([0-9]{2}[\/\-][0-9]{2}[\/\-][0-9]{2,4})",
        "escolaridade": r"(?:escolaridade)\s*[:\-]?\s*([^\n\r]+)",
        "turno": r"(?:turno|hor[aá]rio)\s*[:\-]?\s*([^\n\r]+)",
        "sexo": r"(?:sexo|g[eê]nero)\s*[:\-]?\s*([^\n\r]+)",
        "indicacao": r"(?:indica[cç][aã]o|observa[cç][aã]o|obs\.?)\s*[:\-]?\s*([^\n\r]+)",
    }
    resultado: Dict[str, str] = {}
    for campo, regex in padroes.items():
        m = re.search(regex, texto, re.IGNORECASE)
        resultado[campo] = m.group(1).strip() if m else ""

    # Se Caixa não veio rotulada, tenta pegar uma letra isolada nas primeiras 3 linhas (topo central)
    if not resultado.get("caixa"):
        primeiras_linhas = "\n".join(texto.splitlines()[:3])
        m_topo = re.search(r"^\s*([A-Z])\s*$", primeiras_linhas, re.MULTILINE)
        if m_topo:
            resultado["caixa"] = m_topo.group(1).strip()

    return resultado


def _extrair_com_gemini(caminho: Path, api_key: str) -> Optional[Dict[str, str]]:
    """Usa Gemini Vision API para extrair os 12 campos da ficha digitalizada."""
    mime = "image/jpeg" if caminho.suffix.lower() in {".jpg", ".jpeg"} else f"image/{caminho.suffix.lstrip('.').lower()}"
    img_b64 = base64.b64encode(caminho.read_bytes()).decode("utf-8")

    prompt = (
        "Analise esta ficha digitalizada de processo seletivo e extraia exatamente os 12 campos abaixo em JSON puro "
        "(sem markdown, apenas o objeto JSON). Se algum campo não existir ou estiver ilegível, retorne string vazia \"\".\n"
        "Regras importantes:\n"
        "- codigo: Código (N de cadastro)\n"
        "- nome: Nome completo\n"
        "- idade: Idade (apenas número)\n"
        "- telefone: Telefone\n"
        "- bairro: Bairro\n"
        "- regiao: Região\n"
        "- caixa: A letra da caixa que aparece no topo central da ficha\n"
        "- inscricao: Data de inscrição no formato DD/MM/AAAA\n"
        "- escolaridade: Escolaridade\n"
        "- turno: Turno\n"
        "- sexo: Sexo\n"
        "- indicacao: Campo Observação / Indicação\n"
    )

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime, "data": img_b64}},
                ]
            }
        ],
        "generationConfig": {"response_mime_type": "application/json"},
    }

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        text = body["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)
    except Exception:
        return None


def _extrair_com_tesseract(caminho: Path) -> Optional[str]:
    """Tenta rodar Tesseract OCR local se estiver instalado no Windows."""
    tesseract_cmd = shutil.which("tesseract")
    if not tesseract_cmd:
        return None
    try:
        proc = subprocess.run(
            [tesseract_cmd, str(caminho), "stdout", "-l", "por"],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout
    except Exception:
        pass
    return None


def extrair_ficha(caminho: Path) -> Dict[str, object]:
    """Lê uma ficha (imagem ou txt) e retorna os campos extraídos + metadados."""
    aviso = ""
    dados: Dict[str, str] = {}

    if caminho.suffix.lower() == ".txt":
        texto = caminho.read_text(encoding="utf-8", errors="ignore")
        dados = _extrair_por_regex(texto)
    elif caminho.suffix.lower() in EXTENSOES_IMAGEM:
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if api_key:
            gem_res = _extrair_com_gemini(caminho, api_key)
            if gem_res:
                dados = gem_res
        if not dados:
            texto_ocr = _extrair_com_tesseract(caminho)
            if texto_ocr:
                dados = _extrair_por_regex(texto_ocr)
            else:
                aviso = (
                    "OCR automático não configurado (instale Tesseract ou defina GEMINI_API_KEY). "
                    "Preencha os campos na tabela se necessário."
                )

    return {"arquivo": caminho.name, "dados": dados, "aviso": aviso}


def listar_arquivos_pasta(pasta: Path) -> List[Path]:
    """Lista arquivos suportados na pasta de entrada em ordem alfabética."""
    if not pasta.exists() or not pasta.is_dir():
        return []
    return sorted(
        [p for p in pasta.iterdir() if p.is_file() and p.suffix.lower() in EXTENSOES_SUPORTADAS],
        key=lambda p: p.name.lower(),
    )
