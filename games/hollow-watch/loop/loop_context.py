"""Print what a fresh session needs to take the next Hollow Watch round.

A cron round starts with no chat context, so this is the whole handover: the goal, the
one action to take, the gate that will judge it, and the gates still open. It prints and
nothing else, so a change detector sees a changed digest only when the state really
changed.

  python games/hollow-watch/loop/loop_context.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
STATE = Path(__file__).parent / 'loop-state.json'
ORDER = {'verified': 0, 'unverified': 1, 'no-script': 2, 'failed': 3, 'blocked': 4}


def main():
    state = json.loads(STATE.read_text(encoding='utf-8'))
    print(f'REPO {ROOT}')
    print(f'ROUND {state["round"]}, last run {state["last_run"]}')
    print()
    print('GOAL')
    print(f'  {state["goal"]}')
    print(f'  Full statement and the rules of a round: {state["goal_doc"]}')
    print()

    action = state['next_action']
    print('NEXT ACTION, do this one and not another')
    print(f'  gate: {action["gate"]}')
    print(f'  why:  {action["why"]}')
    print(f'  step: {action["first_step"]}')
    gate = state['gates'].get(action['gate'], {})
    print(f'  verify with: {gate.get("verify", "no command recorded")}')
    print()

    print('GATES')
    for name, gate in sorted(state['gates'].items(), key=lambda kv: (ORDER.get(kv[1]['status'], 9), kv[0])):
        line = f'  [{gate["status"]:>10}] {name}'
        if gate.get('value'):
            line += f' = {gate["value"]}'
        print(line)
        if gate.get('note'):
            print(f'               {gate["note"]}')
    print()

    remaining = [n for n, g in state['gates'].items() if g['status'] != 'verified']
    print(f'{len(remaining)} of {len(state["gates"])} gates still open')
    print()
    print('CONSTRAINTS')
    for rule in state['constraints']:
        print(f'  - {rule}')
    print()
    if state['actions']:
        print('LAST ROUNDS')
        for entry in state['actions'][-5:]:
            print(f'  {entry}')
    else:
        print('LAST ROUNDS: none yet')


if __name__ == '__main__':
    main()
