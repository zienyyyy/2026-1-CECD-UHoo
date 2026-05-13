"""
FINDER 멀티 에이전트 쇼핑 보조 서비스 — LLM 모델 비교 스크립트
EXAONE / Qwen2.5 / Llama3.1 을 동일 시나리오로 테스트하고 결과를 비교한다.

시나리오 구성 (Agent 3 reasoning 품질 비교):
  A. 명확한 매칭    — 대부분의 feature가 사용자 선호와 일치
  B. 상충 신호      — 원하는 특성과 피해야 할 특성이 동시에 높은 상품
  C. 카테고리 전환  — 스킨케어 feature set (베이스 메이크업과 다른 기준)
  D. 거절 케이스    — 핵심 선호가 상품과 정반대
  E. 2개 상품 비교  — 두 후보 중 더 적합한 상품 선택
  F. RAG 취향 보정  — 사용자 벡터는 중립, RAG 컨텍스트가 글로우 선호를 강하게 시사

사용법:
  python compare_models.py                  # 전체 시나리오 전체 모델
  python compare_models.py --scenario 1     # 시나리오 번호 지정 (1~5)
  python compare_models.py --model qwen     # 특정 모델만
  python compare_models.py --list-models    # 설치된 모델 목록 확인
"""

import argparse
import json
import os
import sys
from datetime import datetime

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from ollama_client import MODELS, generate, is_ollama_running, list_available_models
from prompts.scenarios import ALL_SCENARIOS

console = Console()


def check_environment() -> list[str]:
    """실행 가능한 모델 목록을 반환한다."""
    if not is_ollama_running():
        console.print(Panel(
            "[red]Ollama 서버가 실행 중이 아닙니다.[/red]\n\n"
            "터미널에서 실행하세요:\n"
            "  [bold]ollama serve[/bold]",
            title="오류"
        ))
        sys.exit(1)

    installed = list_available_models()
    available = []
    for key, model_id in MODELS.items():
        if any(model_id in m for m in installed):
            available.append(key)
        else:
            console.print(f"[yellow]⚠ {key} ({model_id}) 미설치 - 건너뜀[/yellow]")
            console.print(f"  설치: [bold]ollama pull {model_id}[/bold]")

    if not available:
        console.print(Panel(
            "[red]사용 가능한 모델이 없습니다.[/red]\n\n"
            "아래 명령어로 모델을 설치하세요:\n"
            "  ollama pull exaone3.5:7.8b\n"
            "  ollama pull qwen2.5:7b\n"
            "  ollama pull llama3.1:8b",
            title="모델 없음"
        ))
        sys.exit(1)

    return available


def run_scenario(scenario: dict, model_keys: list[str]) -> list[dict]:
    results = []
    console.print(f"\n[bold cyan]▶ 시나리오: {scenario['name']}[/bold cyan]")

    for key in model_keys:
        model_id = MODELS[key]
        console.print(f"  [{key}] {model_id} 호출 중...", end=" ")

        resp = generate(
            model=model_id,
            prompt=scenario["prompt"],
            system=scenario.get("system", ""),
        )
        resp.prompt_name = scenario["name"]

        status = "[green]✓[/green]" if resp.success else "[red]✗[/red]"
        console.print(f"{status} {resp.elapsed_sec:.1f}s")

        # response 필드는 모델이 반환한 원문 그대로 저장 — 절대 가공/요약하지 않음
        results.append({
            "model": key,
            "model_id": model_id,
            "scenario": scenario["name"],
            "success": resp.success,
            "elapsed_sec": round(resp.elapsed_sec, 2),
            "response": resp.response,          # 원문 그대로
            "parsed_json": resp.parsed_json,    # JSON 파싱 성공 시 객체, 아니면 null
            "error": resp.error,
            "json_valid": resp.parsed_json is not None,
        })

    return results


def print_comparison_table(all_results: list[dict]):
    table = Table(title="모델 성능 비교 요약", box=box.ROUNDED, show_lines=True)
    table.add_column("시나리오", style="cyan", min_width=18)
    table.add_column("모델", style="magenta")
    table.add_column("성공", justify="center")
    table.add_column("응답시간", justify="right")
    table.add_column("JSON 유효", justify="center")
    table.add_column("응답 미리보기", max_width=50)

    for r in all_results:
        success_icon = "✓" if r["success"] else "✗"
        json_icon = "✓" if r["json_valid"] else "-"
        # 미리보기는 화면 출력용으로만 자름 — 저장되는 데이터와 무관
        preview = (r["response"] or r.get("error", ""))[:80].replace("\n", " ")

        table.add_row(
            r["scenario"],
            r["model"],
            f"[green]{success_icon}[/green]" if r["success"] else f"[red]{success_icon}[/red]",
            f"{r['elapsed_sec']}s",
            f"[green]{json_icon}[/green]" if r["json_valid"] else f"[dim]{json_icon}[/dim]",
            preview,
        )

    console.print(table)


def print_model_stats(all_results: list[dict]):
    stats: dict[str, dict] = {}
    for r in all_results:
        m = r["model"]
        if m not in stats:
            stats[m] = {"success": 0, "total": 0, "json_valid": 0, "elapsed": []}
        stats[m]["total"] += 1
        if r["success"]:
            stats[m]["success"] += 1
        if r["json_valid"]:
            stats[m]["json_valid"] += 1
        stats[m]["elapsed"].append(r["elapsed_sec"])

    table = Table(title="모델별 통계", box=box.SIMPLE_HEAVY)
    table.add_column("모델", style="bold")
    table.add_column("성공률", justify="center")
    table.add_column("JSON 성공률", justify="center")
    table.add_column("평균 응답시간", justify="right")

    for model, s in stats.items():
        success_rate = f"{s['success']}/{s['total']} ({s['success']/s['total']*100:.0f}%)"
        json_rate = f"{s['json_valid']}/{s['total']} ({s['json_valid']/s['total']*100:.0f}%)"
        avg_time = f"{sum(s['elapsed'])/len(s['elapsed']):.1f}s"
        table.add_row(model, success_rate, json_rate, avg_time)

    console.print(table)


def save_results(all_results: list[dict]):
    """
    모델 응답을 원문 그대로 JSON 파일에 저장한다.
    response 필드는 모델이 반환한 텍스트를 전혀 수정하지 않고 저장한다.
    """
    os.makedirs("results", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join("results", f"compare_{timestamp}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    console.print(f"\n[dim]결과 저장 완료: {path}[/dim]")
    console.print(f"[dim]총 {len(all_results)}개 결과 저장됨[/dim]")
    return path


def main():
    parser = argparse.ArgumentParser(description="LLM 모델 비교 테스트")
    parser.add_argument("--scenario", type=int, help="시나리오 번호 (1~5)")
    parser.add_argument("--model", type=str, help="모델 키 (exaone/qwen/llama)")
    parser.add_argument("--list-models", action="store_true", help="설치된 모델 목록 출력")
    args = parser.parse_args()

    console.print(Panel("[bold]LLM 모델 비교 테스트[/bold]\nEXAONE · Qwen2.5 · Llama3.1", title="시작"))

    if args.list_models:
        if not is_ollama_running():
            console.print("[red]Ollama 서버가 실행 중이 아닙니다.[/red]")
            sys.exit(1)
        models = list_available_models()
        console.print("설치된 모델:", models)
        return

    available_models = check_environment()

    if args.model:
        if args.model not in available_models:
            console.print(f"[red]{args.model} 사용 불가. 가능한 모델: {available_models}[/red]")
            sys.exit(1)
        target_models = [args.model]
    else:
        target_models = available_models

    if args.scenario:
        if not 1 <= args.scenario <= len(ALL_SCENARIOS):
            console.print(f"[red]시나리오 번호는 1~{len(ALL_SCENARIOS)} 범위여야 합니다.[/red]")
            sys.exit(1)
        scenarios = [ALL_SCENARIOS[args.scenario - 1]]
    else:
        scenarios = ALL_SCENARIOS

    console.print(f"\n실행 계획: 시나리오 {len(scenarios)}개 × 모델 {len(target_models)}개 = {len(scenarios)*len(target_models)}회 호출\n")

    all_results = []
    for scenario in scenarios:
        results = run_scenario(scenario, target_models)
        all_results.extend(results)

    console.print("\n" + "=" * 60)
    print_comparison_table(all_results)
    print_model_stats(all_results)
    save_results(all_results)


if __name__ == "__main__":
    main()
