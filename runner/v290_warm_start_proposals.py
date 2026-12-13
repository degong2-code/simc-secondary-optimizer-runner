"""Research-only proposal hints layered on the existing v290 planner.

Only exact feasible base-B vectors are accepted. No prior DPS, SEM, case
receipt, rating measurement, or simulated effect is transferred.
"""
import v290_multiscale_adaptive_policy as base

SCHEMA="v290_warm_start_interleaved_proposals_v1"
MAX_HINTS=5
MIN_BUDGET=24
MAX_BUDGET=64  # Bound research replay cost to the present product cap.


def validate(vectors, total, lower, upper, max_native_calls):
    base.need(type(vectors) is list and 1<=len(vectors)<=MAX_HINTS and
              MIN_BUDGET<=max_native_calls<=MAX_BUDGET,"WARM_START_HINTS_OR_BUDGET")
    keys=[]
    for vector in vectors:
        base.need(type(vector) is dict and set(vector)==set(base.STATS) and
                  all(type(v) is int for v in vector.values()),
                  "WARM_START_EXACT_BASE_VECTOR_REQUIRED")
        key=base.legacy.key(vector)
        base.need(base.legacy.eligible(key,total,lower,upper),
                  "WARM_START_VECTOR_OUTSIDE_CURRENT_BOUNDS")
        base.need(key not in keys,"WARM_START_DUPLICATE_VECTOR")
        keys.append(key)
    return [base.legacy.to_target(v) for v in keys]


def next_plan(observations, *, vectors, **kwargs):
    # Retain every original admission check and its stopping/precision
    # behavior. Interleave hints only with early scout proposals, never
    # override a precision request or a exhausted Native budget.
    planned=base.next_plan(observations,**kwargs)
    action=planned["next_request"]
    if (action is None or action["phase"]!="scout" or
            len(observations) not in (1,3,5,7,9)):
        return planned
    observed={base.legacy.key(row["target"]) for row in observations}
    for hint in vectors:
        if base.legacy.key(hint) not in observed:
            return dict(planned,decision="WARM_START_UNMEASURED_HINT",
                        next_request=dict(action,target=dict(hint)))
    return planned


def audit(observations, *, vectors, **kwargs):
    # All rows are already individually authenticated by the durable runner.
    # Also verify the deterministic warm-start proposal sequence.
    for i,row in enumerate(observations):
        proposal=next_plan(observations[:i],vectors=vectors,
                           native_calls_used=i,**kwargs)
        action=proposal["next_request"]
        base.need(action is not None and all(
            row[k]==action[k] for k in ("target","phase","iterations")),
            "WARM_START_REPLAY_PROPOSAL_DRIFT")
