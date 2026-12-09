"""Upstream comparison methods. Suggested paths are for inspection and may omit dependencies."""

from ._catalog_entry import Entry

BASELINES = (
    Entry(
        "agentlab",
        "AgentLab",
        "baseline",
        ("agents", "web", "desktop", "interactive"),
        "Compare browser policies using the generic agent and BrowserGym experiment framework.",
        "https://github.com/ServiceNow/AgentLab",
        revision="8488c564eea0525aaff5dea189bb03a9b529546e",
        provider="github",
        paths=(
            "src/agentlab/agents/generic_agent/generic_agent.py",
            "src/agentlab/experiments/study.py",
            "src/agentlab/benchmarks/setup_benchmark.py",
            "README.md",
            "LICENSE",
        ),
        paper="https://arxiv.org/abs/2412.05467",
        notes=(
            "Apache-2.0 code. Provision the selected environment separately. WebArena "
            "needs hosted sites and resets. Match observation and action settings."
        ),
    ),
    Entry(
        "aide",
        "AIDE",
        "baseline",
        ("data-agent", "ml", "search"),
        (
            "Compare tree search over candidate machine learning programs under a fixed "
            "training budget."
        ),
        "https://github.com/WecoAI/aideml",
        revision="b39bb0e145e7785bcbc29e1b5d123f01d8f04c2c",
        provider="github",
        paths=(
            "aide/agent.py",
            "aide/interpreter.py",
            "aide/run.py",
            "README.md",
            "LICENSE",
        ),
        paper="https://arxiv.org/abs/2502.13138",
        notes=(
            "MIT code. Supply a model, training data and isolated compute. Keep validation "
            "feedback separate from final grading."
        ),
    ),
    Entry(
        "blade-agents",
        "BLADE analysis baselines",
        "baseline",
        ("data-agent", "science", "analysis", "react"),
        (
            "Compare alternative analysis paths using the released generation and ReAct "
            "baselines."
        ),
        "https://github.com/behavioral-data/BLADE",
        revision="6118fa8d5007b91aa8c91c518182db82446a4547",
        provider="github",
        paths=(
            "blade_bench/baselines/agent/react_agent.py",
            "blade_bench/baselines/lm/gen_analysis.py",
            "blade_bench/baselines/run.py",
            "README.md",
            "LICENSE",
        ),
        paper="https://arxiv.org/abs/2408.09667",
        notes=(
            "Apache-2.0 code with separate data terms. Preserve transformations, "
            "statistical choices and evaluator settings."
        ),
    ),
    Entry(
        "chain-of-table",
        "Chain-of-Table",
        "baseline",
        ("data-agent", "table-qa", "reasoning"),
        (
            "Compare explicit sequences of table transformations and inspect the released "
            "TabFact runner."
        ),
        "https://github.com/google-research/chain-of-table",
        revision="1fd716c608f56e7d9d156ead432219c7ab9008af",
        provider="github",
        paths=("run_tabfact.py", "operations", "utils", "README.md", "LICENSE"),
        paper="https://arxiv.org/abs/2401.04398",
        notes=(
            "Apache-2.0 code. Archived upstream. Requires benchmark inputs and model "
            "access. Match the task and prompt protocol."
        ),
    ),
    Entry(
        "chess",
        "CHESS",
        "baseline",
        ("data-agent", "sql", "text-to-sql", "retrieval"),
        "Study context retrieval, schema selection and candidate SQL generation.",
        "https://github.com/ShayanTalaei/CHESS",
        revision="3d6e835f858d26885d21d4bc0215aeecf855efbe",
        provider="github",
        paths=(
            "src/main.py",
            "src/preprocess.py",
            "src/workflow",
            "README.md",
            "LICENSE",
        ),
        paper="https://arxiv.org/abs/2405.16755",
        notes=(
            "Apache-2.0 code. Requires databases, preprocessing and model configuration. "
            "Account for retrieval and generation separately."
        ),
    ),
    Entry(
        "da-code-agent",
        "DA-Code agent",
        "baseline",
        ("data-agent", "analysis", "code"),
        (
            "Inspect the benchmark authors' agent for multi-step data science programming "
            "and artifact creation."
        ),
        "https://github.com/yiyihum/da-code",
        revision="b211daf51fdc9b52d5087c9df28ac50191bcabed",
        provider="github",
        paths=("run.py", "da_agent/agent", "evaluate.py", "README.md", "LICENSE"),
        paper="https://arxiv.org/abs/2410.07331",
        notes=(
            "MIT code. The released workflow requires Docker, task workspaces and separate "
            "grading assets."
        ),
    ),
    Entry(
        "dail-sql",
        "DAIL-SQL",
        "baseline",
        ("data-agent", "sql", "text-to-sql", "prompting"),
        (
            "Compare demonstration selection, prompt formats and self-consistency for "
            "text-to-SQL."
        ),
        "https://github.com/BeachWang/DAIL-SQL",
        revision="2061f68112222083134a0c9e2877961ff315ff44",
        provider="github",
        paths=(
            "generate_question.py",
            "ask_llm.py",
            "prompt",
            "README.md",
            "LICENSE.txt",
        ),
        paper="https://arxiv.org/abs/2308.15363",
        notes=(
            "Apache-2.0 code. Requires preprocessing, demonstration data and a model. "
            "Verify compatibility with the chosen provider API."
        ),
    ),
    Entry(
        "data-formulator",
        "Data Formulator",
        "baseline",
        ("data-agent", "visualization", "interactive", "analysis"),
        (
            "Study interactive data transformation and visualization with the "
            "application's agent components."
        ),
        "https://github.com/microsoft/data-formulator",
        revision="5477f0e236426dc8f74a498ec400414fba7fbc0f",
        provider="github",
        paths=("py-src/data_formulator/agents", "README.md", "LICENSE"),
        paper="https://arxiv.org/abs/2309.10094",
        notes=(
            "MIT code. Running the application needs additional frontend and backend "
            "files. Record human interactions and model settings."
        ),
    ),
    Entry(
        "dataagentbench-scaffold",
        "Berkeley DataAgentBench shared agent",
        "baseline",
        ("data-agent", "discovery", "retrieval", "analysis"),
        (
            "Compare methods using the common multi-source scaffold, its tools and access "
            "rules."
        ),
        "https://github.com/ucbepic/DataAgentBench",
        revision="bf0751f801daf90ccf8bcc2b7910313a5e66e4f6",
        provider="github",
        paths=(
            "common_scaffold/DataAgent.py",
            "common_scaffold/config.py",
            "run_agent.py",
            "SUBMISSION_RUBRIC.md",
            "README.md",
        ),
        paper="https://arxiv.org/abs/2603.20576",
        notes=(
            "Check source permissions. Requires external data stores and task setup. "
            "Preserve source access traces and dataset-level aggregation."
        ),
    ),
    Entry(
        "databench-baseline",
        "SemEval DataBench competition baseline",
        "baseline",
        ("data-agent", "analysis", "table-qa", "databench"),
        (
            "Generate table analysis code with quantized Stable Code and compare full or "
            "Lite answers using the organizers' implementation."
        ),
        "https://github.com/jorses/databench_eval",
        revision="65f92cfad4f986f5496170f6bbcee48323f56c2f",
        provider="github",
        paths=(
            "examples/competition_baseline.py",
            "src/databench_eval",
            "README.md",
            "LICENSE",
        ),
        paper="https://aclanthology.org/2025.semeval-1.324/",
        notes=(
            "MIT code. The script expects local model weights, llama.cpp, task assets and "
            "specific paths. Isolate generated code."
        ),
    ),
    Entry(
        "datascibench-interpreter",
        "DataSciBench interpreter",
        "baseline",
        ("data-agent", "analysis", "code", "science"),
        (
            "Study the benchmark's customized Data Interpreter role and task execution "
            "workflow."
        ),
        "https://github.com/THUDM/DataSciBench",
        revision="84ef3d4d94d7362a5149cf14a73dc168fc4f2f33",
        provider="github",
        paths=(
            "role/sci_data_interpreter.py",
            "experiments/run_examples.py",
            "experiments/evaluate.py",
            "README.md",
        ),
        paper="https://arxiv.org/abs/2502.13897",
        notes=(
            "Check reuse rights before redistribution. The repository includes a bundled "
            "framework and large non-code directories. Select paths carefully."
        ),
    ),
    Entry(
        "dca-curator",
        "DCA-Bench curator",
        "baseline",
        ("data-agent", "cleaning", "discovery", "curation"),
        "Inspect the released curator implementations for identifying dataset issues.",
        "https://github.com/TRAIS-Lab/dca-bench",
        revision="f19b3077832802f65baaa25cd614c6bd5ae9602b",
        provider="github",
        paths=(
            "pipeline/run_inference.py",
            "pipeline/models/openai/openai_model.py",
            "pipeline/run_evaluation.py",
            "README.md",
            "LICENSE",
        ),
        paper="https://arxiv.org/abs/2406.07275",
        notes=(
            "Apache-2.0 code. Match hints and judge configuration. Verify model API "
            "availability and dataset access before budgeting a run."
        ),
    ),
    Entry(
        "din-sql",
        "DIN-SQL",
        "baseline",
        ("data-agent", "sql", "text-to-sql", "prompting"),
        "Compare decomposed prompting and SQL self-correction on Spider or BIRD.",
        "https://github.com/MohammadrezaPourreza/Few-shot-NL2SQL-with-prompting",
        revision="0474801616130413b024fd008b016a190684649e",
        provider="github",
        paths=("DIN-SQL.py", "DIN-SQL_BIRD.py", "README.md", "LICENSE.txt"),
        paper="https://arxiv.org/abs/2304.11015",
        notes=(
            "MIT code. Supply task files and a compatible model API. Track any changes to "
            "the original model and prompt stages."
        ),
    ),
    Entry(
        "discoverybench-agents",
        "DiscoveryBench coder and ReAct agents",
        "baseline",
        ("data-agent", "science", "discovery", "react"),
        (
            "Compare direct code generation with iterative actions for data-driven "
            "hypothesis discovery."
        ),
        "https://github.com/allenai/discoverybench",
        revision="c31fcf011e070f021a5f5b906896d0821f6880e8",
        provider="github",
        paths=(
            "agents",
            "discovery_agent.py",
            "discovery_eval.py",
            "README.md",
            "LICENSE",
        ),
        paper="https://arxiv.org/abs/2407.01725",
        notes=(
            "The repository license describes database terms. Check code and individual "
            "source rights. Budget for model inference and grading."
        ),
    ),
    Entry(
        "ditto",
        "Ditto",
        "baseline",
        ("data-agent", "integration", "entity-matching"),
        (
            "Compare entity resolution against a pretrained transformer trained on labeled "
            "record pairs."
        ),
        "https://github.com/megagonlabs/ditto",
        revision="52985564a93fb11308439516d3e17a033d43ec8f",
        provider="github",
        paths=("train_ditto.py", "matcher.py", "ditto_light", "README.md", "LICENSE"),
        paper="https://arxiv.org/abs/2004.00584",
        notes=(
            "Apache-2.0 code. Supply labeled pairs, pretrained weights and training "
            "compute. Account for candidate blocking separately."
        ),
    ),
    Entry(
        "infiagent",
        "InfiAgent DA-Agent",
        "baseline",
        ("data-agent", "analysis", "table-qa", "dabench", "react"),
        (
            "Run the authors' ReAct-style data analysis pipeline and inspect DABench "
            "response reformatting."
        ),
        "https://github.com/InfiAgent/InfiAgent",
        revision="3d6c4a70198e0a41fadf539f5b43c88b8c1a2d9c",
        provider="github",
        paths=(
            "pipeline/src/infiagent/agent/react/async_react_agent.py",
            "examples/DA-Agent/eval_closed_form.py",
            "examples/DA-Agent/reformat.py",
            "examples/DA-Agent/README.md",
            "LICENSE",
        ),
        paper="https://arxiv.org/abs/2401.05507",
        notes=(
            "Apache-2.0 code. Needs a model and code execution environment. The DA-Agent "
            "README and Hub card give different data terms. Check the specific release "
            "before reuse."
        ),
    ),
    Entry(
        "jupiter",
        "Jupiter",
        "baseline",
        ("data-agent", "analysis", "table-qa", "dabench", "search"),
        (
            "Study notebook-based data analysis, repeated sampling and value-guided search "
            "on DABench or DSBench."
        ),
        "https://github.com/microsoft/Jupiter",
        revision="ffe8cac1765b326731a423c3546e6af0d67dc8d8",
        provider="github",
        paths=(
            "infiagent_evaluation/inference.py",
            "infiagent_evaluation/inference_vote.py",
            "mcts_search/inference/inference_value_guided.py",
            "README.md",
            "LICENSE",
        ),
        paper="https://arxiv.org/abs/2509.09245",
        notes=(
            "MIT code. Budget for model serving, search and sandbox setup. Record which "
            "inference and voting settings were used."
        ),
    ),
    Entry(
        "lida",
        "LIDA",
        "baseline",
        ("data-agent", "visualization", "analysis"),
        (
            "Compare chart generation from dataset summaries and candidate visualization "
            "goals."
        ),
        "https://github.com/microsoft/lida",
        revision="d892e20be0cf8263644f2575f097ccecebebf812",
        provider="github",
        paths=(
            "lida/components/manager.py",
            "lida/components/viz",
            "README.md",
            "LICENSE",
        ),
        paper="https://aclanthology.org/2023.acl-demo.11/",
        notes=(
            "MIT code. Configure the generation backend and isolate chart execution. "
            "Retain rendering and evaluation settings."
        ),
    ),
    Entry(
        "metagpt-di",
        "MetaGPT Data Interpreter",
        "baseline",
        ("data-agent", "analysis", "table-qa", "dabench", "planning"),
        (
            "Compare task decomposition, tool selection and iterative code execution using "
            "the Data Interpreter role."
        ),
        "https://github.com/FoundationAgents/MetaGPT",
        revision="11cdf466d042aece04fc6cfd13b28e1a70341b1f",
        provider="github",
        paths=(
            "metagpt/roles/di/data_interpreter.py",
            "examples/di/InfiAgent-DABench/DABench.py",
            "examples/di/InfiAgent-DABench/README.md",
            "examples/di/README.md",
            "LICENSE",
        ),
        paper="https://arxiv.org/abs/2402.18679",
        notes=(
            "MIT code. Requires MetaGPT, model configuration and an isolated runtime. "
            "Record changes from the original paper version."
        ),
    ),
    Entry(
        "mini-swe-agent",
        "mini-SWE-agent",
        "baseline",
        ("agents", "coding", "software"),
        "Compare a compact shell-based coding agent on repository issues using its SWE-bench runner.",
        "https://github.com/SWE-agent/mini-swe-agent",
        revision="04d809ceab9df28f9adaed044884180159172930",
        provider="github",
        paths=(
            "src/minisweagent/agents/default.py",
            "src/minisweagent/run/benchmarks/swebench.py",
            "README.md",
            "LICENSE.md",
        ),
        paper="https://arxiv.org/abs/2405.15793",
        notes=(
            "MIT code. Upstream cites the related SWE-agent paper. Record this smaller "
            "implementation separately. Isolate shell commands and grade patches with "
            "the matching harness."
        ),
    ),
    Entry(
        "mle-bench-agents",
        "MLE-bench agent runners",
        "baseline",
        ("data-agent", "ml", "evaluation"),
        (
            "Inspect the benchmark's agent registry and launchers for AIDE, MLAgentBench "
            "and OpenDevin comparisons."
        ),
        "https://github.com/openai/mle-bench",
        revision="3f3a50b15ed3a7362562dd3153bae373dde8f4d5",
        provider="github",
        paths=(
            "agents/registry.py",
            "agents/run.py",
            "agents/README.md",
            "run_agent.py",
            "LICENSE",
        ),
        paper="https://arxiv.org/abs/2410.07095",
        notes=(
            "Review repository and competition terms. The runners need separate "
            "environments, agent dependencies and potentially large Kaggle downloads."
        ),
    ),
    Entry(
        "raha-baran",
        "Raha and Baran",
        "baseline",
        ("data-agent", "cleaning", "repair"),
        (
            "Use learned error detection and correction as non-LLM controls for data "
            "cleaning."
        ),
        "https://github.com/BigDaMa/raha",
        revision="7be1334b8c7bbdac3f47ef514fb3e1e8c5fc181c",
        provider="github",
        paths=(
            "raha/detection.py",
            "raha/correction.py",
            "raha/benchmark.py",
            "README.md",
            "LICENSE.md",
        ),
        paper="https://doi.org/10.1145/3299869.3324956",
        notes=(
            "Apache-2.0 code. Match the annotation budget and keep clean references "
            "private. The README links the separate Baran paper."
        ),
    ),
    Entry(
        "react",
        "ReAct",
        "baseline",
        ("agents", "reasoning", "tool-use", "prompting"),
        "Inspect the original task-specific prompts and loops for interleaving reasoning and actions.",
        "https://github.com/ysymyth/ReAct",
        revision="6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9",
        provider="github",
        paths=("hotpotqa.ipynb", "wikienv.py", "wrappers.py", "README.md", "LICENSE"),
        paper="https://arxiv.org/abs/2210.03629",
        notes=(
            "MIT code. Review notebooks before execution. Match task data, model and "
            "environment. A transfer to a new benchmark needs adapted prompts and tools."
        ),
    ),
    Entry(
        "scienceagentbench-agent",
        "ScienceAgentBench agent",
        "baseline",
        ("data-agent", "science", "code", "analysis"),
        (
            "Inspect the benchmark's inference agent for implementing scientific analysis "
            "programs."
        ),
        "https://github.com/OSU-NLP-Group/ScienceAgentBench",
        revision="cc87b58cddf3954673c8ed29ac0d5a4a081b5d00",
        provider="github",
        paths=("agent.py", "run_infer.py", "run_eval.py", "README.md", "LICENSE"),
        paper="https://arxiv.org/abs/2410.05080",
        notes=(
            "MIT code. Obtain permitted scientific data separately and replicate the task "
            "environments. Some grading uses a vision model."
        ),
    ),
    Entry(
        "spider-agent",
        "Spider-Agent",
        "baseline",
        ("data-agent", "sql", "text-to-sql", "enterprise"),
        "Select a Spider 2.0 agent for the Lite, dbt or warehouse workflow.",
        "https://github.com/xlang-ai/Spider2",
        revision="cafb867313aab4e674652054198f383cf4018943",
        provider="github",
        paths=(
            "methods/spider-agent-lite/run.py",
            "methods/spider-agent-lite/spider_agent/agent",
            "methods/spider-agent-dbt/run.py",
            "README.md",
            "LICENSE",
        ),
        paper="https://arxiv.org/abs/2411.07763",
        notes=(
            "MIT code. The tracks differ in tools and grading. Some require hosted "
            "warehouse access with potential query charges."
        ),
    ),
    Entry(
        "spreadsheetbench-agent",
        "SpreadsheetBench inference",
        "baseline",
        ("data-agent", "spreadsheet", "analysis"),
        (
            "Compare single-pass and iterative spreadsheet editing using the released "
            "inference scripts."
        ),
        "https://github.com/RUCKBReasoning/SpreadsheetBench",
        revision="49b73a94775fb489063f60ca1865e3a650079a79",
        provider="github",
        paths=(
            "inference/inference_single.py",
            "inference/inference_multiple.py",
            "evaluation/evaluation.py",
            "README.md",
        ),
        paper="https://arxiv.org/abs/2406.14991",
        notes=(
            "Check reuse rights. Needs spreadsheet files, a model and isolated code "
            "execution. Follow the workbook recalculation protocol."
        ),
    ),
    Entry(
        "taskweaver",
        "TaskWeaver",
        "baseline",
        ("data-agent", "analysis", "planning", "tools"),
        (
            "Use a code-first agent framework as a comparison for planning, plugins and "
            "persistent analysis state."
        ),
        "https://github.com/microsoft/TaskWeaver",
        revision="d44ddef23f90059fb17999d3095db4240e98f955",
        provider="github",
        paths=(
            "taskweaver/planner/planner.py",
            "taskweaver/__main__.py",
            "auto_eval/taskweaver_eval.py",
            "README.md",
            "LICENSE",
        ),
        paper="https://arxiv.org/abs/2311.17541",
        notes=(
            "MIT code. Archived upstream. Pin its dependencies, configure a model and "
            "isolate generated programs."
        ),
    ),
)
