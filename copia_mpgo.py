"""Cópia do que vem do portal do MPGO (editais, eventos da ESUMP, Diário Oficial e pauta do CSMP).

O portal do MPGO não aceita conexões dos servidores do GitHub Actions (a conexão expira), mas
responde de computadores no Brasil. Este script roda num computador daqui, salva o resultado em
`dados/mpgo.json` e, com --publicar, faz o commit e o push desse arquivo (o push dispara a
publicação do site). Na publicação, quando o portal não responde, o coletor usa esta cópia.

Uso: python copia_mpgo.py [--publicar]
"""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ARQUIVO = Path(__file__).parent / "dados" / "mpgo.json"


def ler(chave):
    """O valor salvo na cópia para essa parte, ou None."""
    try:
        return json.loads(ARQUIVO.read_text(encoding="utf-8")).get(chave)
    except (OSError, ValueError):
        return None


def atualizar():
    """Coleta cada parte e salva; uma parte que falhar mantém o valor anterior da cópia.
    Devolve True se algo mudou (sem contar a hora da coleta)."""
    import agendas
    import domp
    import editais
    import esump

    try:
        atual = json.loads(ARQUIVO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        atual = {}
    partes = {
        "editais": editais.coletar,
        "esump": esump.coletar,
        "domp": lambda: domp.coletar(anterior=atual.get("domp")),
        "csmp": lambda: agendas.agenda_csmp(agendas.hoje_brasilia()),
    }
    novo = {k: v for k, v in atual.items() if k in partes}
    for chave, funcao in partes.items():
        try:
            novo[chave] = funcao()
            print(f"[copia_mpgo] {chave}: ok")
        except Exception as erro:
            print(f"[copia_mpgo] {chave}: falhou ({erro}); fica o valor anterior")
    mudou = novo != {k: v for k, v in atual.items() if k in partes}
    novo["coletado"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    ARQUIVO.write_text(json.dumps(novo, ensure_ascii=False, indent=1), encoding="utf-8")
    return mudou


def publicar():
    """Commit e push só de dados/mpgo.json."""
    pasta = ARQUIVO.parent.parent
    git = lambda *args: subprocess.run(["git", *args], cwd=pasta, check=True)
    git("add", "--", str(ARQUIVO))
    git("commit", "-m", "Cópia do portal do MPGO (editais, ESUMP, Diário Oficial e CSMP)", "--", str(ARQUIVO))
    git("pull", "--rebase", "--autostash")
    git("push")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.path.insert(0, str(Path(__file__).parent))
    mudou = atualizar()
    print("[copia_mpgo] mudou" if mudou else "[copia_mpgo] sem novidades")
    if mudou and "--publicar" in sys.argv:
        publicar()
