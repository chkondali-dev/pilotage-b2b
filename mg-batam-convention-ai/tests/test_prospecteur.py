import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llm import agents


def test_role_is_registered():
    assert agents._ROLE_FILE["prospecteur"] == "prospecteur.md"


def test_system_prompt_loads_agent():
    system = agents._system_prompt("prospecteur")
    assert "Grille de qualification" in system
    assert "Règles transverses SMG" in system


def test_prospecter_calls_chat_with_agent_system(monkeypatch):
    calls = {}
    def fake_chat(prompt, role="analyse", system=None):
        calls.update(prompt=prompt, role=role, system=system)
        return "fiche de qualification"
    monkeypatch.setattr(agents.client, "chat", fake_chat)
    assert agents.prospecter("Notes sur un prospect", "notes.md") == "fiche de qualification"
    assert calls["role"] == "analyse"
    assert "Notes sur un prospect" in calls["prompt"]
    assert "Grille de qualification" in calls["system"]
