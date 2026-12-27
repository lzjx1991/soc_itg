# soc_itg

SoC 集成工具（ITG）与集成 demo。

| 目录 | 内容 |
|------|------|
| `itg_script/` | 集成脚本（工具本体，含 CRG 引擎）→ 详见 [`itg_script/README.md`](itg_script/README.md) |
| `itg_demo/` | 集成 demo（11 个 repo + `build_demo.py`） |

## 快速开始

```bash
source itg_script/env.sh                 # PYTHONPATH + bin/soc-itg 入 PATH
cd itg_demo
soc-itg set DIR $PWD/eda_work            # EDA 工作目录(可选)

cd repo_top
soc-itg itg --top itg_demo_top           # 按 dependence 自底向上集成
soc-itg vcs --top itg_demo_top           # 生成 filelist 并编译出 simv
soc-itg verdi --top itg_demo_top --com   # 批处理编译 + 打开 Verdi GUI
```

> `itg_demo` 的 `generated/`、`build/`、`eda_work/` 为运行产物，不纳入版本管理；克隆后跑一次 `soc-itg itg` 即可重新生成。
