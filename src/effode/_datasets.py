"""Pinned public dataset selections and resources with separate access steps."""

from ._catalog_entry import Entry

DATASETS = (
    Entry(
        "dabench",
        "InfiAgent-DABench",
        "dataset",
        ("data-agent", "table-qa", "analysis", "csv"),
        "Answer constrained analysis questions on CSV files.",
        "https://huggingface.co/datasets/infiagent/DABench",
        revision="b455d578e30fee513abd79936cbdf7a6de026cb5",
        provider="huggingface",
        paths=(
            "da-dev-questions.jsonl",
            "da-dev-labels.jsonl",
            "da-dev-tables/test_ave.csv",
        ),
        paper="https://proceedings.mlr.press/v235/hu24s.html",
        notes=(
            "The suggested table covers five dev questions. Use "
            "table='test_ave.csv'. Keep labels private. Hub metadata says "
            "Apache-2.0, while the authors' DA-Agent README marks data CC BY-NC "
            "4.0. Resolve terms before reuse."
        ),
        adapter="effode.data_agent.dabench.tasks",
        branch="data-agent",
    ),
    Entry(
        "databench",
        "SemEval DataBench",
        "dataset",
        ("data-agent", "table-qa", "analysis", "parquet"),
        "Answer typed questions over full or sampled tables.",
        "https://huggingface.co/datasets/cardiffnlp/databench",
        revision="e75d53add267d2f9cfa32efd65ad77f0807adfad",
        provider="huggingface",
        paths=("README.md", "data/025_Data/qa.parquet", "data/025_Data/sample.parquet"),
        paper="https://aclanthology.org/2025.semeval-1.324/",
        notes=(
            "The suggestion is one Lite train table. Read its QA Parquet rows in "
            "order with split='train' and lite=True. Pair sample.parquet with "
            "sample_answer or all.parquet with answer. Check individual table "
            "terms."
        ),
        adapter="effode.data_agent.databench.tasks",
        branch="data-agent",
    ),
    Entry(
        "dabstep",
        "DABstep",
        "dataset",
        ("data-agent", "analysis", "finance", "multi-source"),
        "Reason across payment records, business rules and documentation.",
        "https://huggingface.co/datasets/adyen/DABstep",
        revision="a492c4475a16f6ae13e8a63fe926fd75612425e4",
        provider="huggingface",
        paths=("README.md", "data/tasks/dev.jsonl", "data/context"),
        paper="https://arxiv.org/abs/2506.23719",
        notes=(
            "CC BY 4.0. Use the dev questions and context. The full repository "
            "also contains thousands of submissions and score files that should "
            "stay outside the agent workspace. Follow the upstream submission "
            "rules."
        ),
    ),
    Entry(
        "dataspace",
        "DataSpace",
        "dataset",
        ("data-agent", "analysis", "discovery", "retrieval", "multi-source"),
        "Recover structured answers from heterogeneous workspaces.",
        "https://huggingface.co/datasets/HKUSTDial/DataSpace",
        revision="96be19257d7aa251dbce4771d46a26fc36f6dc52",
        provider="huggingface",
        paths=("README.md", "data/tasks.jsonl"),
        paper="https://arxiv.org/abs/2608.03451",
        notes=(
            "The suggestion contains task metadata. Fetch the multi-gigabyte "
            "release archive separately for execution. Only a subset has public "
            "references. Use upstream table matching."
        ),
    ),
    Entry(
        "finqa",
        "FinQA",
        "dataset",
        ("data-agent", "table-qa", "finance", "reasoning"),
        "Reason numerically over financial report text and tables.",
        "https://github.com/czyssrs/FinQA",
        revision="0f16e2867befa6840783e58be38c9efb9229d742",
        provider="github",
        paths=("README.md", "LICENSE", "dataset/dev.json"),
        paper="https://aclanthology.org/2021.emnlp-main.300/",
        notes=(
            "The dev records include supervision. Hide gold evidence, programs "
            "and answers. Distinguish execution accuracy from program agreement. "
            "Review the repository license and report source terms."
        ),
    ),
    Entry(
        "spider",
        "Spider",
        "dataset",
        ("data-agent", "sql", "text-to-sql"),
        "Map questions to SQL across database schemas.",
        "https://huggingface.co/datasets/xlangai/spider",
        revision="0c350918f3f29ec754f1181c65cdce76cd6c133c",
        provider="huggingface",
        paths=("README.md", "spider/validation-00000-of-00001.parquet"),
        paper="https://arxiv.org/abs/1809.08887",
        notes=(
            "This CC BY-SA 4.0 Hub release supplies question and query records. "
            "Obtain the databases and execution grader separately from the Spider "
            "project. Preserve the cross-database split."
        ),
    ),
    Entry(
        "livesqlbench-lite",
        "LiveSQLBench Base Lite SQLite",
        "dataset",
        ("data-agent", "sql", "text-to-sql", "sqlite"),
        "Evaluate SQL agents locally with schema descriptions, domain knowledge and SQLite databases.",
        "https://huggingface.co/datasets/birdsql/livesqlbench-base-lite-sqlite",
        revision="0664a2f28555faa0dd2947c8c23288df79bcc06b",
        provider="huggingface",
        paths=("README.md", "livesqlbench_data_sqlite.jsonl", "alien"),
        notes=(
            "CC BY-SA 4.0. The suggestion includes one database. Filter tasks "
            "accordingly and reset mutable state. Follow the dataset card to "
            "request complete ground truth and tests."
        ),
    ),
    Entry(
        "bird-interact-lite",
        "BIRD-Interact Lite",
        "dataset",
        ("data-agent", "sql", "interactive", "clarification"),
        "Study clarification and multi-turn database actions on the Lite tasks.",
        "https://huggingface.co/datasets/birdsql/bird-interact-lite",
        revision="f7881a9c2b9630cc4fc13b0c39279740b0a2fd87",
        provider="huggingface",
        paths=("README.md", "bird_interact_data.jsonl"),
        paper="https://arxiv.org/abs/2510.05318",
        notes=(
            "CC BY-SA 4.0. The suggestion lists tasks. Add domain folders, "
            "provision the separate PostgreSQL databases and budget for the user "
            "simulator. Keep private tests and follow-up labels out of prompts."
        ),
    ),
    Entry(
        "bird-interact-full",
        "BIRD-Interact Full",
        "dataset",
        ("data-agent", "sql", "interactive", "clarification"),
        "Evaluate multi-turn database agents on the full task release.",
        "https://huggingface.co/datasets/birdsql/bird-interact-full",
        revision="5d78b0722433c3821e1ebda5d8c39d24070049d7",
        provider="huggingface",
        paths=("README.md", "bird_interact_data.jsonl"),
        paper="https://arxiv.org/abs/2510.05318",
        notes=(
            "CC BY-SA 4.0. Fetch the required domain folders and follow the card "
            "for database access. Record simulator settings and reset the "
            "environment between trials. Report Full separately from Lite."
        ),
    ),
    Entry(
        "dca-bench",
        "DCA-Bench",
        "dataset",
        ("data-agent", "cleaning", "data-quality", "discovery"),
        "Find quality problems in real data under different hint conditions.",
        "https://huggingface.co/datasets/trais-lab/DCA-Bench",
        revision="7199bed3ee1523d9ccc225fd025c73729581df70",
        provider="huggingface",
        paths=("README.md", "open-data-registry/task_meta.json"),
        paper="https://arxiv.org/abs/2406.07275",
        notes=(
            "The suggestion indexes one source. Select its matching files and "
            "inputs for execution. Report hint level and judge settings. Source "
            "files retain individual terms alongside the benchmark license."
        ),
    ),
    Entry(
        "madi-bench",
        "MaDI-Bench",
        "dataset",
        ("data-agent", "integration", "cleaning", "matching"),
        "Evaluate schema matching, normalization, entity matching and fusion.",
        "https://github.com/wbsg-uni-mannheim/MaDI-Bench",
        revision="062058d09c8abd97026e6d4e9908b433753f58d3",
        provider="github",
        paths=("use cases/README.md", "use cases/companies/base/input"),
        paper="https://arxiv.org/abs/2606.30371",
        notes=(
            "Start with the companies domain. Separate evaluation mappings from "
            "method inputs and record difficulty. Check source-specific reuse "
            "terms before sharing merged data."
        ),
    ),
    Entry(
        "spreadsheetbench",
        "SpreadsheetBench",
        "dataset",
        ("data-agent", "spreadsheet", "analysis"),
        "Modify spreadsheets and test the resulting workbooks.",
        "https://huggingface.co/datasets/KAKA22/SpreadsheetBench",
        revision="ab0b742b0fc95b946f212d80ac7771b5531272e4",
        provider="huggingface",
        paths=("README.md", "spreadsheetbench_verified_400.tar.gz"),
        paper="https://arxiv.org/abs/2406.14991",
        notes=(
            "CC BY-SA 4.0. The suggested archive is the verified subset. Account "
            "for extraction space, workbook recalculation and multiple test "
            "inputs. Run generated edits in isolation."
        ),
    ),
    Entry(
        "viseval",
        "VisEval",
        "dataset",
        ("data-agent", "visualization", "charts"),
        "Assess generated visualizations against tabular requests.",
        "https://github.com/microsoft/VisEval",
        revision="55162fac5765d8873180d962cce7e20e75b2c092",
        provider="github",
        paths=("README.md", "viseval_dataset.zip"),
        paper="https://arxiv.org/abs/2407.00981",
        notes=(
            "Extract the archive separately. Isolate generated plotting code. "
            "Rendering, visual correctness and readability use different checks. "
            "Some require a browser or vision model."
        ),
    ),
    Entry(
        "chartqa",
        "ChartQA",
        "dataset",
        ("data-agent", "visualization", "charts", "table-qa"),
        "Answer questions about chart images with visual and numerical reasoning.",
        "https://huggingface.co/datasets/HuggingFaceM4/ChartQA",
        revision="b605b6e08b57faf4359aeb2fe6a3ca595f99b6c5",
        provider="huggingface",
        paths=("README.md", "data/val-00000-of-00001-0f11003c77497969.parquet"),
        paper="https://arxiv.org/abs/2203.10244",
        notes=(
            "This Hub conversion includes images and labels. Budget for large "
            "Parquet shards. Report the scoring tolerance and question source. "
            "Review the Hub card and original chart terms."
        ),
    ),
    Entry(
        "discoverybench",
        "DiscoveryBench",
        "dataset",
        ("data-agent", "science", "discovery", "analysis"),
        "Recover data-driven hypotheses from real and synthetic research tasks.",
        "https://huggingface.co/datasets/allenai/discoverybench",
        revision="e54ec033049d3a0fd95d3c746919cc8c01c25781",
        provider="huggingface",
        paths=(
            "README.md",
            "discoverybench/README.md",
            "discoverybench/real/test/archaeology",
        ),
        paper="https://arxiv.org/abs/2407.01725",
        notes=(
            "The Hub lists ODC-By. The suggestion covers one real domain. "
            "Separate evaluator metadata and answer keys. Follow the upstream "
            "discovery rubric and record judge settings."
        ),
    ),
    Entry(
        "blade",
        "BLADE",
        "dataset",
        ("data-agent", "science", "analysis", "statistics"),
        "Compare analysis choices, transformations and statistical models against expert alternatives.",
        "https://github.com/behavioral-data/BLADE",
        revision="6118fa8d5007b91aa8c91c518182db82446a4547",
        provider="github",
        paths=("README.md", "blade_bench/datasets/affairs"),
        paper="https://arxiv.org/abs/2408.09667",
        notes=(
            "The authors specify ODC-By for data. Withhold annotations and answer "
            "keys. Record the analysis task and evaluator settings. Isolate "
            "generated code."
        ),
    ),
    Entry(
        "scienceagentbench",
        "ScienceAgentBench",
        "dataset",
        ("data-agent", "science", "analysis", "coding"),
        "Produce scientific analyses and artifacts from research tasks.",
        "https://huggingface.co/datasets/osunlp/ScienceAgentBench",
        revision="9c6e96c9e74572e979b0930ee735041cef528cb7",
        provider="huggingface",
        paths=("README.md", "data/verified-00000-of-00001.parquet"),
        paper="https://arxiv.org/abs/2410.05080",
        notes=(
            "The suggestion contains verified task records. Follow the project "
            "for separate workspaces and grading. Respect per-instance licenses "
            "and restrictions on redistribution."
        ),
    ),
    Entry(
        "toolace",
        "ToolACE",
        "dataset",
        ("agents", "tool-use", "training"),
        "Extract first assistant turns from synthetic tool-use conversations.",
        "https://huggingface.co/datasets/Team-ACE/ToolACE",
        revision="6bda777c88d21e5a204703c1ee45597a8fa4f734",
        provider="huggingface",
        paths=("README.md", "data.json"),
        paper="https://arxiv.org/abs/2409.00920",
        notes=(
            "Apache-2.0 training data. Read the JSON array in source order before "
            "filtering and keep later messages private. Define the evaluation "
            "split and metric explicitly."
        ),
        adapter="effode.toolace.first_turns",
    ),
    Entry(
        "bfcl",
        "BFCL V4 simple_python",
        "dataset",
        ("agents", "tool-use", "evaluation"),
        "Evaluate single Python function calls using the Berkeley Function Calling Leaderboard protocol.",
        "https://github.com/ShishirPatil/gorilla",
        revision="f7cf7359b7ac615a0b294831c5ba2bc95ee4a000",
        provider="github",
        paths=(
            "berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_simple_python.json",
        ),
        notes=(
            "The suggestion is the public question file for all 400 tasks. Use "
            "the matching model handler in a separate isolated grader. Its "
            "decoder can evaluate generated expressions. Report category accuracy "
            "only."
        ),
        adapter="effode.bfcl.simple_python",
    ),
    Entry(
        "tau2-bench",
        "τ²-Bench (tau2-bench)",
        "dataset",
        ("agents", "interactive", "tool-use"),
        "Evaluate multi-turn customer service with shared user and agent actions.",
        "https://github.com/sierra-research/tau2-bench",
        revision="d92229001ad574251e4696545abcae1e74c3edaf",
        provider="github",
        paths=("README.md", "data/tau2/domains/retail"),
        paper="https://arxiv.org/abs/2506.07982",
        notes=(
            "The suggestion covers retail assets. Use the matching simulator and "
            "split, isolate evaluator state and budget for repeated user and "
            "agent calls. Specify the repeat metric."
        ),
    ),
    Entry(
        "mind2web",
        "Mind2Web",
        "dataset",
        ("agents", "web", "trajectories"),
        "Predict actions on recorded web tasks.",
        "https://huggingface.co/datasets/osunlp/Mind2Web",
        revision="17ece8eb89862368edc0cc806acee6fca5163474",
        provider="huggingface",
        paths=("README.md", "data/train/train_0.json"),
        paper="https://arxiv.org/abs/2306.06070",
        notes=(
            "The suggestion includes one training shard. Check size before "
            "transfer. Respect the authors' test archive and redistribution "
            "instructions. Report generalization splits separately."
        ),
    ),
    Entry(
        "swe-bench-verified",
        "SWE-bench Verified",
        "dataset",
        ("agents", "coding", "software"),
        "Resolve repository issues evaluated by project tests.",
        "https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified",
        revision="78f471bf655a3137b2e8a75af1501690ec009ec3",
        provider="huggingface",
        paths=("README.md", "data/test-00000-of-00001.parquet"),
        paper="https://arxiv.org/abs/2310.06770",
        notes=(
            "Records include reference patches. Expose only permitted fields. "
            "Obtain the official harness separately and budget for large isolated "
            "build environments. Report infrastructure failures."
        ),
    ),
    Entry(
        "swe-gym",
        "SWE-Gym OpenHands sampled trajectories",
        "dataset",
        ("agents", "coding", "trajectories", "training"),
        "Study actions, patches and outcomes from software engineering attempts.",
        "https://huggingface.co/datasets/SWE-Gym/OpenHands-Sampled-Trajectories",
        revision="baf3a4e4bff514d48ddc08a93a2ade5c126212c7",
        provider="huggingface",
        paths=("README.md", "data/train.raw-00000-of-00003.parquet"),
        paper="https://arxiv.org/abs/2412.21139",
        notes=(
            "Inspect shard size and underlying repository licenses. Group "
            "attempts by issue before splitting to prevent overlap."
        ),
    ),
    Entry(
        "terminal-bench",
        "Terminal-Bench 2.0",
        "dataset",
        ("agents", "coding", "terminal"),
        "Evaluate terminal agents on executable tasks with task-specific checks.",
        "https://github.com/harbor-framework/terminal-bench-2",
        revision="2fd12b88aafdd04a52c298e3940bcb189f9766d6",
        provider="github",
        paths=("README.md", "multi-source-data-merger"),
        notes=(
            "The suggestion is one data-merging task. Use Harbor and isolated "
            "environments for execution. Keep solutions and tests outside "
            "agent-visible files."
        ),
    ),
    Entry(
        "dataagentbench",
        "Berkeley DataAgentBench",
        "dataset",
        ("data-agent", "analysis", "retrieval", "multi-source", "sql"),
        "Answer questions across fragmented enterprise sources under explicit access rules.",
        "https://github.com/ucbepic/DataAgentBench",
        paper="https://arxiv.org/abs/2603.20576",
        notes=(
            "Use the upstream downloader for external databases and Git LFS "
            "assets. Budget several GB. Preserve source access traces and use the "
            "published dataset-level aggregation."
        ),
    ),
    Entry(
        "bird",
        "BIRD",
        "dataset",
        ("data-agent", "sql", "text-to-sql"),
        "Evaluate database-grounded SQL with external knowledge.",
        "https://bird-bench.github.io/",
        paper="https://arxiv.org/abs/2305.03111",
        notes=(
            "Choose the database and dialect release upstream. Provision the "
            "matching database bundle and grader. Respect test access rules and "
            "report execution and efficiency protocols separately."
        ),
    ),
    Entry(
        "spider2",
        "Spider 2.0",
        "dataset",
        ("data-agent", "sql", "text-to-sql", "enterprise"),
        "Solve enterprise SQL and data engineering tasks across environments.",
        "https://spider2-sql.github.io/",
        paper="https://arxiv.org/abs/2411.07763",
        notes=(
            "Choose a track before downloading. Some tasks require warehouse "
            "credentials and billable queries. Use the corresponding project "
            "files, dialect and evaluation revision."
        ),
    ),
    Entry(
        "da-code",
        "DA-Code",
        "dataset",
        ("data-agent", "coding", "analysis"),
        "Generate and execute multi-step data analysis programs.",
        "https://github.com/yiyihum/da-code",
        paper="https://arxiv.org/abs/2410.07331",
        notes=(
            "Obtain source and gold archives separately from the authors. Keep "
            "grading files private. Budget for container images and use isolated "
            "execution."
        ),
    ),
    Entry(
        "datascibench",
        "DataSciBench",
        "dataset",
        ("data-agent", "coding", "analysis"),
        "Assess generated data science programs and task artifacts.",
        "https://huggingface.co/datasets/zd21/DataSciBench",
        paper="https://arxiv.org/abs/2502.13897",
        notes=(
            "Accept the Hub access terms first. Keep the ground truth archive "
            "separate from task inputs. Follow the matching upstream evaluator "
            "and isolate code execution."
        ),
    ),
    Entry(
        "mle-bench",
        "MLE-bench",
        "dataset",
        ("data-agent", "ml", "training"),
        "Build machine learning solutions under competition-specific metrics.",
        "https://github.com/openai/mle-bench",
        paper="https://arxiv.org/abs/2410.07095",
        notes=(
            "Use the upstream preparation tool with authorized Kaggle access. "
            "Check competition terms and disk, accelerator and time budgets. "
            "Separate Lite results from the full suite."
        ),
    ),
    Entry(
        "rein",
        "REIN",
        "dataset",
        ("data-agent", "cleaning", "data-quality", "ml"),
        "Measure error detection, repair and downstream model effects.",
        "https://github.com/mohamedyd/rein-benchmark",
        notes=(
            "Follow the authors' separate dataset links and optional knowledge "
            "base setup. Keep clean references private and preserve "
            "dataset-specific terms."
        ),
    ),
    Entry(
        "table-union-search",
        "Table Union Search",
        "dataset",
        ("data-agent", "discovery", "retrieval", "integration"),
        "Rank candidate tables for row union.",
        "https://github.com/RJMillerLab/table-union-search-benchmark",
        notes=(
            "Choose a corpus and matching ground truth from the upstream download "
            "links. Budget for the table collection and local indexes."
        ),
    ),
    Entry(
        "gaia",
        "GAIA",
        "dataset",
        ("agents", "multi-source", "tool-use"),
        "Answer general assistant questions with tools and attachments.",
        "https://huggingface.co/datasets/gaia-benchmark/GAIA",
        paper="https://arxiv.org/abs/2311.12983",
        notes=(
            "Accept the gated dataset terms. Keep attachments paired with "
            "questions. Validation answers are available locally, while test "
            "answers remain private. Observe redistribution restrictions."
        ),
    ),
    Entry(
        "webarena",
        "WebArena",
        "dataset",
        ("agents", "web", "interactive"),
        "Evaluate task completion in stateful websites.",
        "https://github.com/web-arena-x/webarena",
        notes=(
            "Provision the matching site snapshots, accounts and browser "
            "environment using the upstream guide. Reset site state between runs."
        ),
    ),
    Entry(
        "osworld",
        "OSWorld",
        "dataset",
        ("agents", "desktop", "interactive"),
        "Measure desktop task completion using environment state.",
        "https://github.com/xlang-ai/OSWorld",
        notes=(
            "Follow the upstream virtual machine setup. Budget for disk images, "
            "restore state between trials and report platform and interaction "
            "limits."
        ),
    ),
)
