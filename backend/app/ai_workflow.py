import json
from datetime import date, timedelta

from fastapi import HTTPException
from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.ollama_client import generate, model_name
from app.policies import retrieve_policies
from app.workflow import OnboardingState, validate_details


class GeneratedTask(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    title: str = Field(min_length=5, max_length=240)
    source_ids: list[str] = Field(min_length=1, max_length=1)


class GeneratedPlan(BaseModel):
    model_config = ConfigDict(extra='forbid')
    tasks: list[GeneratedTask] = Field(min_length=3, max_length=10)


class AIState(OnboardingState, total=False):
    sources: list[dict]
    generation_mode: str
    model_name: str


def retrieve(state):
    request = state['request']
    query = f"Onboarding {request['job_title']} {request['department']} {request['location']}: HR documents, IT equipment and access, manager welcome"
    return {'sources': retrieve_policies(query, request['department'], request['location'])}


def draft_with_ai(state):
    prompt = 'Draft exactly one concrete task per supplied policy passage. Each task must cite exactly one source_ids value copied from that passage. Cover every passage once. Write a short action title faithful to the passage, without dates, names of teams, or invented requirements. The application assigns the policy owner and date.\n'
    prompt += json.dumps({'request': state['request'], 'policies': state['sources']})
    try:
        plan = GeneratedPlan.model_validate_json(generate(prompt, GeneratedPlan.model_json_schema()))
        evidence = {p['id']: p for p in state['sources']}
        cited = [t.source_ids[0] for t in plan.tasks]
        if set(cited) != set(evidence) or len(cited) != len(evidence):
            raise ValueError('Missing, duplicate, or unknown policy citation')
        start = date.fromisoformat(state['request']['start_date'])
        tasks = [{
            'title': t.title, 'owner_team': evidence[t.source_ids[0]]['owner_team'],
            'due_date': (start + timedelta(days=evidence[t.source_ids[0]]['days_from_start'])).isoformat(),
            'source_ids': t.source_ids,
        } for t in plan.tasks]
    except (ValidationError, ValueError, OverflowError) as exc:
        raise HTTPException(502, 'Model output failed validation. No plan was saved; retry or choose the rules-based plan.') from exc
    return {'tasks': tasks, 'status': 'draft', 'generation_mode': 'ai', 'model_name': model_name()}


builder = StateGraph(AIState)
builder.add_node('validate', validate_details)
builder.add_node('retrieve_policies', retrieve)
builder.add_node('draft_with_ai', draft_with_ai)
builder.add_edge(START, 'validate')
builder.add_edge('validate', 'retrieve_policies')
builder.add_edge('retrieve_policies', 'draft_with_ai')
builder.add_edge('draft_with_ai', END)
ai_graph = builder.compile()
