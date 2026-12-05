"""Opt-in end-to-end check. Creates a fictional request, approved plan and demo tickets."""
from datetime import date, timedelta
import httpx


def main():
    with httpx.Client(base_url='http://127.0.0.1:8000', timeout=360) as client:
        def call(method, path, **kwargs):
            response = client.request(method, path, **kwargs)
            if not response.is_success:
                raise RuntimeError(f'{path}: HTTP {response.status_code}: {response.text}')
            return response.json()

        call('POST', '/policies/seed')
        request = call('POST', '/onboarding-requests', json={
            'employee_name': 'Local AI Smoke Test', 'job_title': 'Backend Engineer',
            'department': 'Engineering', 'location': 'Berlin',
            'start_date': (date.today() + timedelta(days=30)).isoformat(),
        })
        plan = call('POST', f"/onboarding-requests/{request['id']}/plan?mode=ai")
        assert plan['generation_mode'] == 'ai' and plan['sources']
        evidence = {p['id']: p for p in plan['sources']}
        for task in plan['tasks']:
            source = evidence[task['source_ids'][0]]
            assert task['owner_team'] == source['owner_team']
            expected = date.fromisoformat(request['start_date']) + timedelta(days=source['days_from_start'])
            assert task['due_date'] == expected.isoformat()
        pid = plan['id']
        blocked = client.post(f'/plans/{pid}/execute')
        assert blocked.status_code == 409
        call('POST', f'/plans/{pid}/review')
        call('POST', f'/plans/{pid}/decision', json={'decision': 'approve'})
        tickets = call('POST', f'/plans/{pid}/execute')
        repeated = call('POST', f'/plans/{pid}/execute')
        assert tickets == repeated and len(tickets) == len(plan['tasks'])
        saved = call('GET', f"/onboarding-requests/{request['id']}/plan")
        assert saved['status'] == 'approved' and saved['id'] == pid
        print(f"Live AI, vector retrieval, approval and MCP execution passed: {len(tickets)} tickets.")
        print(f"Request ID: {request['id']}")


if __name__ == '__main__':
    main()
