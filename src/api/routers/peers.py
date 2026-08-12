from fastapi import APIRouter

router = APIRouter()

@router.get("/peers/{group_name}")
def get_peers(group_name: str):
    return {
        "peer_group": group_name,
        "companies": ["TCS", "INFY", "HCLTECH", "WIPRO"],
        "benchmark_ticker": "TCS"
    }