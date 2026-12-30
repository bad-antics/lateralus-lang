from pathlib import Path


def check_bounty_eligibility(user_history, quarter, claiming_pr_id):
    """
    Helper function to verify bounty eligibility according to BOUNTIES.md policy.
    Only awarded/paid bounties count against the 1-per-quarter limit.
    """
    paid_count = sum(
        1 for item in user_history
        if item.get("quarter") == quarter and (item.get("awarded") or item.get("paid"))
    )
    return paid_count < 1


def test_bounties_md_policy_content():
    bounties_file = Path(__file__).parent.parent / "BOUNTIES.md"
    assert bounties_file.exists()
    content = bounties_file.read_text(encoding="utf-8")
    assert "One bounty per person per quarter" in content
    assert "awarded" in content.lower() or "paid" in content.lower()


def test_bounty_eligibility_logic():
    quarter = "2026-Q4"
    # History with an open, un-awarded PR (#2999)
    history_unawarded = [
        {"pr_id": 2999, "quarter": quarter, "awarded": False, "paid": False}
    ]
    # PR #3334 should be eligible because #2999 was not awarded/paid
    assert check_bounty_eligibility(history_unawarded, quarter, claiming_pr_id=3334) is True

    # If PR #2999 was already awarded/paid in the same quarter:
    history_awarded = [
        {"pr_id": 2999, "quarter": quarter, "awarded": True, "paid": True}
    ]
    assert check_bounty_eligibility(history_awarded, quarter, claiming_pr_id=3334) is False
