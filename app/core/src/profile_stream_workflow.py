import cProfile
import pstats
import asyncio
from io import StringIO
from pstats import SortKey

from app.core.src.workflow import WorkFlow  # <-- Correct import

async def profile_stream_workflow(workflow_instance, user_message, **kwargs):
    results = []
    async for item in workflow_instance.stream_workflow(user_message, **kwargs):
        results.append(item)
    return results

def run_profiling(workflow_instance, user_message, **kwargs):
    profiler = cProfile.Profile()
    profiler.enable()

    results = asyncio.run(
        profile_stream_workflow(workflow_instance, user_message, **kwargs)
    )

    profiler.disable()

    ps = pstats.Stats(profiler)
    ps.strip_dirs()

    print("\n" + "=" * 80)
    print("TOP 30 FUNCTIONS BY CUMULATIVE TIME")
    print("=" * 80)
    ps.sort_stats(SortKey.CUMULATIVE)
    ps.print_stats(30)

    print("\n" + "=" * 80)
    print("TOP 20 FUNCTIONS BY TOTAL TIME")
    print("=" * 80)
    ps.sort_stats(SortKey.TIME)
    ps.print_stats(20)

    print("\n" + "=" * 80)
    print("CALLERS OF KEY FUNCTIONS")
    print("=" * 80)
    ps.print_callers(10)

    return results

    profiler = cProfile.Profile()
    profiler.enable()
    results = asyncio.run(
        profile_stream_workflow(workflow_instance, user_message, **kwargs)
    )
    profiler.disable()
    s = StringIO()
    ps = pstats.Stats(profiler, stream=s)
    ps.strip_dirs()
    ps.sort_stats(SortKey.CUMULATIVE)
    print("\n" + "="*80)
    print("TOP 30 FUNCTIONS BY CUMULATIVE TIME")
    print("="*80)
    ps.print_stats(30)
    print("\n" + "="*80)
    print("TOP 20 FUNCTIONS BY TOTAL TIME")
    print("="*80)
    ps.sort_stats(SortKey.TIME)
    ps.print_stats(20)
    print("\n" + "="*80)
    print("CALLERS OF KEY FUNCTIONS")
    print("="*80)
    ps.print_callers(10)
    stats_output = s.getvalue()
    return results, stats_output

if __name__ == "__main__":
    workflow = WorkFlow()
    test_message = "I want MSc in finance fall intake?"
    test_excluded_ids = []
    test_conversation = None
    test_username = "test_user"
    print("Running performance profiling...")
    results, stats = run_profiling(
        workflow,
        test_message,
        excluded_ids=test_excluded_ids,
        conversation_messages=test_conversation,
        username=test_username
    )
    print(f"\n\n{'='*80}")
    print("RESULTS SUMMARY")
    print('='*80)
    print(f"Total items yielded: {len(results)}")
    print(f"Metadata: {workflow.get_stream_metadata()}")
    print("\nFirst few items:")
    for i, item in enumerate(results[:5]):
        print(f"  {i}: {str(item)[:100]}...")