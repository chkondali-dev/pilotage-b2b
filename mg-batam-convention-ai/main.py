"""
Convention AI — CLI. Point d'entrée de l'assistant.

Usage :
    python main.py audit <fichier>
    python main.py risque <fichier>
    python main.py comparer <version_a> <version_b>
    python main.py prospecter "<contexte>"      # prospecteur : pré-qualification MG/BATAM
    python main.py analyser-pv <pv_fichier>     # pv_analyste : structure un PV
    python main.py formule <analyse_pv.md>      # formulateur : choisit le template
    python main.py negocier <contexte>
    python main.py comex <dossier_ou_texte>
    python main.py workflow revue_complete <fichier> [--negocier]
    python main.py workflow nouvelle <contexte>
    python main.py workflow renouvellement <fichier> [--performance "texte"]
    python main.py indexer            # indexe KNOWLEDGE/ dans la mémoire
    python main.py question "texte"   # question avec contexte KNOWLEDGE (RAG)
    python main.py register CODE "Client" --scenario "04-Amicale seule" --garantie "Cession"
                                     # ajoute/met à jour le suivi conventions_signees.csv (local)
"""
import argparse
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # ponytail: console Windows + emojis
sys.path.insert(0, str(Path(__file__).resolve().parent))

from llm import agents, brain, client, rag
import workflows


def _read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8", errors="ignore")


def main() -> None:
    p = argparse.ArgumentParser(prog="convention-ai")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("audit", help="Audit clause par clause")
    sp.add_argument("fichier")
    sp.add_argument("--rag", action="store_true", help="Enrichir avec KNOWLEDGE/")

    sp = sub.add_parser("risque", help="Analyse de risque grille SMG")
    sp.add_argument("fichier")

    sp = sub.add_parser("comparer", help="Comparer deux versions")
    sp.add_argument("version_a")
    sp.add_argument("version_b")

    sp = sub.add_parser("analyser-pv", help="Analyser un PV de réunion (pv_analyste)")
    sp.add_argument("fichier")

    sp = sub.add_parser("formule", help="Proposer la formule contractuelle (formulateur)")
    sp.add_argument("fichier", help="Analyse PV (markdown) — produite par analyser-pv")

    sp = sub.add_parser("negocier", help="Fiche de négociation")
    sp.add_argument("contexte")

    sp = sub.add_parser("comex", help="Décision comex")
    sp.add_argument("dossier")

    sp = sub.add_parser("workflow")
    sp.add_argument("type", choices=["revue_complete", "nouvelle", "renouvellement"])
    sp.add_argument("fichier", nargs="?")
    sp.add_argument("--negocier", action="store_true")
    sp.add_argument("--performance", default="")

    sub.add_parser("indexer", help="Indexer KNOWLEDGE/ (RAG)")

    sp = sub.add_parser("brain", help="Pipeline de raisonnement : Intent Planner → Context Pack → DeepSeek")
    sp.add_argument("demande", help="Demande en langage naturel")
    sp.add_argument("--mode", choices=["expert", "dg", "technique", "commercial", "audit"],
                    default="expert", help="Rendu du Decision Renderer (défaut : expert)")

    sp = sub.add_parser("question", help="Question avec RAG sur KNOWLEDGE/")
    sp.add_argument("texte")

    sp = sub.add_parser("prospecter", help="Fiche de pré-qualification prospect")
    sp.add_argument("contexte")

    sp = sub.add_parser("register", help="Ajouter/met à jour une convention dans le suivi (CSV local)")
    sp.add_argument("code")
    sp.add_argument("client")
    sp.add_argument("--scenario", default="")
    sp.add_argument("--garantie", default="")
    sp.add_argument("--statut", default="Prospection")
    sp.add_argument("--date-signature", default="")
    sp.add_argument("--notes", default="")

    args = p.parse_args()

    if args.cmd == "audit":
        doc = _read(args.fichier)
        prompt = doc
        if args.rag:
            prompt = rag.enrichir_prompt(f"audit convention {Path(args.fichier).stem}", doc)
        print(agents.audit(prompt, args.fichier) or "❌ Échec LLM")
    elif args.cmd == "risque":
        print(agents.analyse_risque(_read(args.fichier), args.fichier) or "❌ Échec LLM")
    elif args.cmd == "comparer":
        print(agents.comparer(_read(args.version_a), _read(args.version_b)) or "❌ Échec LLM")
    elif args.cmd == "analyser-pv":
        print(agents.analyser_pv(_read(args.fichier), args.fichier) or "❌ Échec LLM")
    elif args.cmd == "formule":
        print(agents.proposer_formule(_read(args.fichier)) or "❌ Échec LLM")
    elif args.cmd == "negocier":
        print(agents.preparer_negociation(args.contexte) or "❌ Échec LLM")
    elif args.cmd == "comex":
        print(agents.synthese_comex(args.dossier) or "❌ Échec LLM")
    elif args.cmd == "workflow":
        if args.type == "revue_complete":
            if not args.fichier:
                p.error("workflow revue_complete requiert <fichier>")
            workflows.revue_complete(args.fichier, renégocier=args.negocier)
        elif args.type == "nouvelle":
            if not args.fichier:
                p.error("workflow nouvelle requiert <contexte>")
            workflows.nouvelle_convention(args.fichier)
        elif args.type == "renouvellement":
            if not args.fichier:
                p.error("workflow renouvellement requiert <fichier>")
            workflows.renouvellement(args.fichier, args.performance)
    elif args.cmd == "indexer":
        n = rag.indexer()
        print(f"✅ {n} chunks indexés depuis KNOWLEDGE/")
    elif args.cmd == "brain":
        print(brain.raisonner(args.demande, mode=args.mode) or "❌ Échec LLM")
    elif args.cmd == "question":
        prompt = rag.enrichir_prompt(args.texte, args.texte)
        system = "Tu es un expert des conventions B2B SMG (MG, BATAM, cession sur salaire). Réponds en français, factuel, cité si possible."
        print(client.chat(prompt, role="analyse", system=system) or "❌ Échec LLM")
    elif args.cmd == "prospecter":
        print(agents.prospecter(args.contexte) or "❌ Échec LLM")
    elif args.cmd == "register":
        res = workflows.register_convention(
            args.code, args.client, scenario=args.scenario, garantie=args.garantie,
            statut=args.statut, date_signature=args.date_signature, notes=args.notes)
        print(f"✅ Convention {res} dans {workflows.CSV_SIGNEES}")


if __name__ == "__main__":
    main()
