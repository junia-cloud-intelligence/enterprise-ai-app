import json
from typing_extensions import TypedDict
from backend.services import models
from backend.services.telemetry import stage
from backend.agents import sql_agent, document_agent
from backend.agents.prompts import SEMANTICS, ROUTER, DOCUMENT_QUERY, SYNTHESIS

class State(TypedDict,total=False):
    question:str
    history:list
    route:str
    sql_question:str
    document_question:str
    sql_result:dict
    documents:list
    answer:str
    direct_answer:str
    suggestions:list
    trace:list


def route(s):
    with stage("rag.route") as span:
        q = s["question"]
        h = s.get("history", [])

        if models.provider() != "none":
            plan = models.chat_json(
                ROUTER + "\n" + SEMANTICS,
                json.dumps({"question": q, "history": h}),
                max_tokens=450,
            )
            r = plan.get("route")
            if r not in ("sql", "documents", "both", "general", "clarify"):
                r = "clarify"

            span.set_attribute("rag.route", r)

            return {
                "route": r,
                "sql_question": str(plan.get("sql_question") or q)[:1200],
                "document_question": str(plan.get("document_question") or q)[:1200],
                "direct_answer": str(
                    plan.get("direct_answer") or
                    "Could you clarify what you would like to know?"
                )[:1200],
                "trace": ["Intent classified: " + r],
            }

        text = q.lower()
        doc = any(w in text for w in [
            "policy", "policies", "refund", "warranty",
            "procedure", "shipping", "return eligibility"
        ])
        sql = any(w in text for w in [
            "revenue", "sales", "orders", "sold", "top",
            "highest", "quantity", "region", "total", "best-selling"
        ])

        r = "both" if doc and sql else "documents" if doc else "sql"
        span.set_attribute("rag.route", r)

        return {
            "route": r,
            "sql_question": q,
            "document_question": q,
            "trace": ["Offline intent classified: " + r],
        }

def sql_node(s):
    with stage("rag.sql") as span:
        result = sql_agent.run(s["sql_question"])

        rows = result.get("rows", [])
        span.set_attribute("rag.sql.has_query", bool(result.get("sql")))
        span.set_attribute("rag.sql.row_count", len(rows))

        trace_message = (
            "Read-only SQL executed; chart selected from result columns"
            if result.get("sql")
            else "SQL limitation identified; no query executed"
        )

        return {
            "sql_result": result,
            "trace": s["trace"] + [trace_message],
        }

def docs_node(s):
    with stage("rag.documents") as span:
        docs = document_agent.run(s["document_question"])

        span.set_attribute("rag.documents.chunk_count", len(docs))

        return {
            "documents": docs,
            "trace": s["trace"] + [
                f"Vector retrieval returned {len(docs)} policy excerpts"
            ],
        }

def answer(s):
    with stage("rag.answer") as span:
        if s["route"] in ("general", "clarify"):
            span.set_attribute("rag.answer.offline", models.provider() == "none")
            return {
                "answer": s["direct_answer"],
                "suggestions": [],
            }

        evidence = {
            "sql": s.get("sql_result"),
            "documents": s.get("documents", []),
        }

        if models.provider() != "none":
            out = models.chat_json(
                SYNTHESIS + "\n" + DOCUMENT_QUERY + "\n" + SEMANTICS,
                json.dumps({
                    "question": s["question"],
                    "evidence": evidence,
                }, default=str),
                max_tokens=850,
            )

            text = str(
                out.get("answer") or
                "No answer was generated. See the evidence below."
            )

            suggestions = out.get("suggestions", [])
            suggestions = [
                x[:200] for x in suggestions[:3] if isinstance(x, str)
            ] if isinstance(suggestions, list) else []

        else:
            text = "Offline demonstration — no LLM configured. "

            if evidence["sql"]:
                text += "See the SQL results below. "

            if evidence["documents"]:
                text += "See the retrieved document excerpts below."
            elif s["route"] in ("documents", "both"):
                text += "No relevant documents found."

            suggestions = []

        span.set_attribute("rag.answer.offline", models.provider() == "none")
        span.set_attribute(
            "rag.answer.document_count",
            len(evidence["documents"]),
        )
        span.set_attribute(
            "rag.answer.has_sql_result",
            bool(evidence["sql"]),
        )

        return {
            "answer": text,
            "suggestions": suggestions,
            "trace": s["trace"] + [
                "Response composed from retrieved evidence"
            ],
        }

def ask(question,history=None):
    from langgraph.graph import StateGraph, START, END
    graph=StateGraph(State)
    for name,fn in [('classify',route),('sql',sql_node),('docs',docs_node),('synthesize',answer)]: graph.add_node(name,fn)
    graph.add_edge(START,'classify')
    graph.add_conditional_edges('classify',lambda s:{'documents':'docs','general':'synthesize','clarify':'synthesize'}.get(s['route'],'sql'),{'docs':'docs','sql':'sql','synthesize':'synthesize'})
    graph.add_conditional_edges('sql',lambda s:'docs' if s['route']=='both' else 'synthesize',{'docs':'docs','synthesize':'synthesize'})
    graph.add_edge('docs','synthesize'); graph.add_edge('synthesize',END)
    return graph.compile().invoke({'question':question,'history':(history or [])[-6:]})
