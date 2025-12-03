"""Tool Retrieval Evaluation Script for GeoWorld v2

This script evaluates the Precision@1 (P@1) metric for tool retrieval in the
GeoWorld v2 ReAct agent system.

P@1 measures whether the correct tool is ranked first when the agent selects
tools based on user queries.

Usage:
    python evaluate_tool_retrieval.py [--output OUTPUT_FILE]
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'src'))

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from react_agent.tools import TOOLS


def load_evaluation_queries(filepath: str = 'tool_retrieval_queries.json') -> Dict:
    """Load evaluation queries from JSON file"""
    query_file = Path(__file__).parent / filepath
    with open(query_file, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_tool_selection(query: str, tools: List, llm) -> str:
    """Get the first tool selected by LLM for the given query

    This simulates the tool selection process in the ReAct agent.

    Args:
        query: User query string
        tools: List of available tools
        llm: Language model for tool selection

    Returns:
        Name of the selected tool (or 'NO_TOOL_SELECTED' if none)
    """
    # Create a prompt that asks the LLM to select the best tool
    tool_descriptions = []
    for tool in tools:
        tool_descriptions.append(
            f"- {tool.name}: {tool.description}"
        )

    tools_text = "\n".join(tool_descriptions)

    prompt = f"""You are a tool selection expert. Given a user query, select the MOST appropriate tool from the available tools.

Available tools:
{tools_text}

User query: {query}

Response format (JSON):
{{
    "selected_tool": "tool_name",
    "reasoning": "brief explanation"
}}

Select the SINGLE most appropriate tool. Return only the JSON, no other text."""

    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        response_text = response.content.strip()

        # Try to parse JSON response
        if response_text.startswith('```json'):
            response_text = response_text.split('```json')[1].split('```')[0].strip()
        elif response_text.startswith('```'):
            response_text = response_text.split('```')[1].split('```')[0].strip()

        result = json.loads(response_text)
        return result.get('selected_tool', 'NO_TOOL_SELECTED')
    except Exception as e:
        print(f"Error in tool selection for query '{query}': {e}")
        return 'ERROR'


def evaluate_p_at_1(queries_data: Dict, tools: List, llm) -> Dict:
    """Evaluate Precision@1 for tool retrieval

    Args:
        queries_data: Evaluation queries dataset
        tools: List of available tools
        llm: Language model for evaluation

    Returns:
        Dictionary containing evaluation results
    """
    queries = queries_data['queries']
    total_queries = len(queries)
    correct_predictions = 0

    results = []

    print(f"\n{'='*80}")
    print(f"Evaluating Tool Retrieval System (P@1)")
    print(f"{'='*80}")
    print(f"Total queries: {total_queries}")
    print(f"Total tools: {len(tools)}")
    print(f"{'='*80}\n")

    for i, query_item in enumerate(queries, 1):
        query_id = query_item['id']
        query_text = query_item['query']
        expected_tool = query_item['expected_tool']
        difficulty = query_item['difficulty']
        query_type = query_item['query_type']

        # Get tool selection
        selected_tool = get_tool_selection(query_text, tools, llm)

        # Check if correct
        is_correct = (selected_tool == expected_tool)
        if is_correct:
            correct_predictions += 1

        # Store result
        result = {
            'query_id': query_id,
            'query': query_text,
            'expected_tool': expected_tool,
            'selected_tool': selected_tool,
            'is_correct': is_correct,
            'difficulty': difficulty,
            'query_type': query_type
        }
        results.append(result)

        # Print progress
        status = "✓" if is_correct else "✗"
        print(f"[{i:2d}/{total_queries}] {status} Query: {query_text[:60]:<60} "
              f"Expected: {expected_tool:<30} Selected: {selected_tool:<30}")

    # Calculate metrics
    p_at_1 = correct_predictions / total_queries if total_queries > 0 else 0.0

    # Calculate metrics by difficulty
    metrics_by_difficulty = {}
    for difficulty in ['easy', 'medium', 'hard']:
        difficulty_results = [r for r in results if r['difficulty'] == difficulty]
        if difficulty_results:
            correct = sum(1 for r in difficulty_results if r['is_correct'])
            total = len(difficulty_results)
            metrics_by_difficulty[difficulty] = {
                'correct': correct,
                'total': total,
                'p_at_1': correct / total
            }

    # Calculate metrics by query type
    metrics_by_type = {}
    for qtype in ['direct', 'implicit', 'ambiguous']:
        type_results = [r for r in results if r['query_type'] == qtype]
        if type_results:
            correct = sum(1 for r in type_results if r['is_correct'])
            total = len(type_results)
            metrics_by_type[qtype] = {
                'correct': correct,
                'total': total,
                'p_at_1': correct / total
            }

    # Calculate metrics by tool
    metrics_by_tool = {}
    tool_names = list(set([r['expected_tool'] for r in results]))
    for tool_name in tool_names:
        tool_results = [r for r in results if r['expected_tool'] == tool_name]
        correct = sum(1 for r in tool_results if r['is_correct'])
        total = len(tool_results)
        metrics_by_tool[tool_name] = {
            'correct': correct,
            'total': total,
            'p_at_1': correct / total
        }

    return {
        'overall_p_at_1': p_at_1,
        'total_queries': total_queries,
        'correct_predictions': correct_predictions,
        'incorrect_predictions': total_queries - correct_predictions,
        'metrics_by_difficulty': metrics_by_difficulty,
        'metrics_by_type': metrics_by_type,
        'metrics_by_tool': metrics_by_tool,
        'detailed_results': results,
        'timestamp': datetime.now().isoformat()
    }


def print_evaluation_report(eval_results: Dict):
    """Print a formatted evaluation report"""
    print(f"\n{'='*80}")
    print(f"EVALUATION RESULTS")
    print(f"{'='*80}\n")

    # Overall metrics
    print(f"Overall Performance:")
    print(f"  Total Queries: {eval_results['total_queries']}")
    print(f"  Correct: {eval_results['correct_predictions']}")
    print(f"  Incorrect: {eval_results['incorrect_predictions']}")
    print(f"  P@1: {eval_results['overall_p_at_1']:.2%}")
    print()

    # By difficulty
    print(f"Performance by Difficulty:")
    for difficulty, metrics in sorted(eval_results['metrics_by_difficulty'].items()):
        print(f"  {difficulty.capitalize():<10} P@1: {metrics['p_at_1']:.2%} "
              f"({metrics['correct']}/{metrics['total']})")
    print()

    # By query type
    print(f"Performance by Query Type:")
    for qtype, metrics in sorted(eval_results['metrics_by_type'].items()):
        print(f"  {qtype.capitalize():<12} P@1: {metrics['p_at_1']:.2%} "
              f"({metrics['correct']}/{metrics['total']})")
    print()

    # By tool
    print(f"Performance by Tool:")
    for tool_name, metrics in sorted(eval_results['metrics_by_tool'].items(),
                                     key=lambda x: x[1]['p_at_1'], reverse=True):
        print(f"  {tool_name:<35} P@1: {metrics['p_at_1']:.2%} "
              f"({metrics['correct']}/{metrics['total']})")
    print()

    # Failed queries
    failed_queries = [r for r in eval_results['detailed_results'] if not r['is_correct']]
    if failed_queries:
        print(f"Failed Queries ({len(failed_queries)}):")
        for result in failed_queries[:10]:  # Show first 10
            print(f"  Query: {result['query']}")
            print(f"    Expected: {result['expected_tool']}")
            print(f"    Selected: {result['selected_tool']}")
            print()
        if len(failed_queries) > 10:
            print(f"  ... and {len(failed_queries) - 10} more")

    print(f"{'='*80}\n")


def save_evaluation_results(eval_results: Dict, output_file: str):
    """Save evaluation results to JSON file"""
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(eval_results, f, ensure_ascii=False, indent=2)

    print(f"Evaluation results saved to: {output_path}")


def main():
    """Main evaluation function"""
    import argparse

    parser = argparse.ArgumentParser(description='Evaluate tool retrieval P@1')
    parser.add_argument('--output', '-o', default='eval_results.json',
                        help='Output file for evaluation results')
    parser.add_argument('--model', '-m', default='gpt-4o-mini',
                        help='LLM model to use for evaluation')
    args = parser.parse_args()

    # Load queries
    print("Loading evaluation queries...")
    queries_data = load_evaluation_queries()
    print(f"Loaded {len(queries_data['queries'])} queries")

    # Initialize LLM
    print(f"Initializing LLM ({args.model})...")
    llm = ChatOpenAI(model=args.model, temperature=0)

    # Load tools
    print(f"Loading tools...")
    tools = TOOLS
    print(f"Loaded {len(tools)} tools")

    # Run evaluation
    eval_results = evaluate_p_at_1(queries_data, tools, llm)

    # Print report
    print_evaluation_report(eval_results)

    # Save results
    save_evaluation_results(eval_results, args.output)

    # Return exit code based on P@1 threshold
    p_at_1 = eval_results['overall_p_at_1']
    if p_at_1 >= 0.9:
        print(f"✅ Excellent! P@1 >= 90%")
        return 0
    elif p_at_1 >= 0.8:
        print(f"✓ Good! P@1 >= 80%")
        return 0
    elif p_at_1 >= 0.7:
        print(f"⚠ Acceptable. P@1 >= 70%")
        return 0
    else:
        print(f"❌ Needs improvement. P@1 < 70%")
        return 1


if __name__ == '__main__':
    sys.exit(main())
