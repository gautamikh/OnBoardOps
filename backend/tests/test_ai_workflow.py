import json

import pytest
from fastapi import HTTPException

from app.ai_workflow import draft_with_ai
from app.ollama_client import ModelUnavailable, embed


def state():
    return {'request': {'start_date': '2027-01-18'}, 'sources': [{'id': f'policy-{i}', 'content': 'Demo', 'owner_team': team, 'days_from_start': -2} for i, team in enumerate(['HR', 'IT', 'Hiring Manager'], 1)]}


def payload():
    return {'tasks': [{'title': f'Prepare {team} onboarding', 'source_ids': [f'policy-{i}']}
                     for i, team in enumerate(['HR', 'IT', 'Hiring Manager'], 1)]}


def test_ai_validates_citations_and_computes_dates(monkeypatch):
    monkeypatch.setattr('app.ai_workflow.generate', lambda *args: json.dumps(payload()))
    result = draft_with_ai(state())
    assert result['tasks'][0]['due_date'] == '2027-01-16'
    assert result['tasks'][0]['source_ids'] == ['policy-1']
    assert result['tasks'][0]['owner_team'] == 'HR'


@pytest.mark.parametrize('bad', ['citation', 'team', 'offset', 'json', 'duplicate'])
def test_invalid_model_output_is_rejected(monkeypatch, bad):
    data = payload()
    if bad == 'duplicate': data['tasks'][1]['source_ids'] = ['policy-1']
    if bad == 'citation': data['tasks'][0]['source_ids'] = ['invented-policy']
    if bad == 'team': data['tasks'][0]['owner_team'] = 'Unknown'
    if bad == 'offset': data['tasks'][0]['days_from_start'] = 999
    output = 'invalid' if bad == 'json' else json.dumps(data)
    monkeypatch.setattr('app.ai_workflow.generate', lambda *args: output)
    with pytest.raises(HTTPException) as exc:
        draft_with_ai(state())
    assert exc.value.status_code == 502


def test_wrong_embedding_dimension_fails(monkeypatch):
    monkeypatch.setattr('app.ollama_client.call_ollama', lambda *args: {'embeddings': [[1.0, 0.0]]})
    with pytest.raises(ModelUnavailable): embed(['test'])
