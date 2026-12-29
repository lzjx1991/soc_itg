# soc_itg — SoC 集成工具

以 **Python 为核心、Tcl 为工具手脚**的 SoC 集成平台：
把「描述 → 集成 → 生成 → 检查 → 版本管理 → EDA 编排」串成闭环。

## 定位

- **第三方**：IP 生成、寄存器配置、IP-XACT 产出（Magillem / Arteris）
- **本工具自研**：多仓 IP 自动组装、pinmux / CRG / top-CSR 生成、top RTL 生成、
  filelist 聚合、EDA 目录编排、IP/配置/版本管理

## 文档

| 文档 | 内容 |
|------|------|
| [`docs/cli.md`](docs/cli.md) | 命令参考（itg / set / filelist / verdi / flow / create …） |
| [`docs/flow.md`](docs/flow.md) | 阶段流水线与 JSON 数据契约 |
| [`docs/repository.md`](docs/repository.md) | 多仓（workspace + submodule）结构 |
| [`docs/architecture.md`](docs/architecture.md) | 分层、模块、生成流水线 |
| [`docs/hierarchy-integration.md`](docs/hierarchy-integration.md) | 层次集成与自动穿端口 |
| [`docs/pinmux-spec.md`](docs/pinmux-spec.md) | pinmux 规格（4 表 + 规则 + 安全 + APB4） |
| [`docs/design-decisions.md`](docs/design-decisions.md) | 决策记录 |
| [`docs/requirements.md`](docs/requirements.md) | 需求细项与开放问题 |
| [`docs/issues.md`](docs/issues.md) | 无人值守执行的问题记录 |

## 当前状态

**多仓集成已端到端跑通**（11 个 repo 的 demo：CPU / AXI 互联 / AXI→AHB / AHB SRAM /
AXI→APB / UART / GPIO / DMA / AXI-stream / glue / CRG）。

已实现：

- IP-XACT 多版本解析与写出：SPIRIT **1.4 / 1.5** + IEEE **1685-2009 / 2014 / 2022**
- workspace 多仓模型、VLNV 依赖解析、`repo_info.yaml` filelist
- 连接与 netlist：接口对接 / 直连 / 广播 / 拼接 / tie / 悬空
- pinmux、CRG（时钟复位树）、top-CSR、regblock（全寄存器类型 + security + PSLVERR）
- top RTL、SDC、filelist、RAL、寄存器文档、初版 TB
- checkers（连接 / 地址 / 位宽）、`itg` 集成、`release`、`deps`、EDA 目录与 filelist 聚合

待办：EDA flow 真实驱动（`syn / cdc_check / upf_check / lint_check / sdc_check` 的 Tcl driver 与结果解析）。

## 快速开始（demo）

环境：Python 3.11（依赖见 `requirements.txt` / `environment.yml`，用 `.venv`）。

```bash
source itg_script/env.sh                        # 设置 PYTHONPATH,并把 bin/soc-itg 加入 PATH
cd itg_demo                                    # demo workspace
soc-itg set DIR $PWD/eda_work                  # 指定 EDA 工作目录(可选,缺省 = workspace 根)
cd repo_top
soc-itg itg    --top itg_demo_top              # 按 dependence 自底向上集成所有 repo
soc-itg verdi  --top itg_demo_top --com        # 生成 filelist → Verdi 批处理编译 → 打开 GUI
                                               # (不加 --com 只开 GUI;--no-run 不开 GUI,仅生成/编译)
soc-itg dc     --top itg_demo_top              # 聚合 filelist → <eda_dir>/repo_top/dc/filelist.f
soc-itg vcs    --top itg_demo_top              # 生成 filelist 并编译出 simv(--no-run 只生成 filelist)
```

demo 产物：`repo_top/generated/rtl/itg_demo_top.v`、`generated/csr/*`、`generated/sdc/*`、
`generated/filelist/{sim,syn,fpga}.f`、`generated/ral/*`、`generated/verify/*`、`generated/crg/*`。

## 命令总览

| 命令 | 作用 |
|------|------|
| `itg [--top]` | **集成入口**：按 `dependence` + `integrate` 自底向上跑完所有阶段 |
| `parse / assemble / check / connect` | 单步：IP-XACT 归一 / 组装 / 检查 / netlist |
| `pinmux / topcsr / crg` | 读 Excel → `build/{pinmux,topcsr,crg}.json` |
| `generate -g top\|csr\|pinmux\|sdc\|ral\|docs\|verify\|all` | 生成产物 |
| `build [-g] [--fail-on-error]` | 单 repo 一键串联 parse→assemble→check→generate |
| `filelist` | 写 `generated/filelist/*.f`，并把 filelist 写回 `<repo>_info.yaml` |
| `set DIR <path>` | 设置 EDA 工作目录（写 `workspace.yaml` 的 `eda_dir`） |
| `verdi / vcs / dc --top …` | 按 `dependence` 聚合 filelist → `<eda_dir>/<repo>/<task>/filelist.f`；`verdi` 开 GUI（`--com` 先编译）、`vcs` 执行编译（`--no-run` 均只生成） |
| `flow <syn\|cdc_check\|upf_check\|lint_check\|sdc_check>` | EDA flow（当前 dry-run） |
| `create --prj P [--sub S] [--init] [--no-git]` | 创建 workspace / 子 repo 脚手架 |
| `ipgen --top <ip> --regs <xlsx>` | 寄存器 Excel + RTL 端口 → IP-XACT |
| `release --version <v>` / `deps` | 版本发布 / 依赖管理 |
| `status / repos / tops / clean / hier` | 信息查询 / 清理 / 层次 RTL |

## soc.yaml 连接语法（无 `type`，自动推断）

```yaml
connections:
  - cpu0.m_axi = axi_ic.s_axi          # 接口对接:按 port-map 逐根连
  - glue0.i = cpu0.ctrl_out            # 单信号直连
  - cpu0.test_en = 1'b0                # tie:接常量
  - cpu0.dbg = none                    # 悬空:.dbg()
  - { driver: crg0.rst_sync, loads: [cpu0.m_axi_aresetn, axi_ic.s_axi_aresetn] }   # 广播(一驱多)
  - { a: [uart0.irq, gpio0.irq, dma0.done], b: cpu0.irq_bus }                        # 拼接(多单bit → bus)
  - insta.a = instc.c [feedthrough instb]                                            # 穿透连接
```

推断规则：有 `driver`+`loads` → 广播；任一侧为列表 → 拼接；方括号内含 `feedthrough` → 穿透；`b` 为 `1'b0/1'b1` → tie；`b` 为 `none` → 悬空；其余字符串 → 接口/直连。

- **广播**：driver 是唯一驱动，`loads` 全部接同一根网（典型 clock/reset）。
- **拼接**：
    - **旧版 YAML 列表**（如 `{a: [d0, d1], b: bus}`）：仍然保持首项为 **LSB (bit0)**。
    - **新版字符串花括号拼接**（如 `bus = {dN, ..., d0}`）：遵循 Verilog 习惯，从 **MSB 到 LSB**。支持 Split 与 Fanout。
- **穿透 (Feedthrough)**：语法为 `insta.a = instc.c [feedthrough instb]`。
    - **Bundle 处理**：自动处理各逻辑成员，`ready` 等握手信号方向自动反转。
    - **端口要求**：如果 `a` 是 Bundle 且包含 `DATA` 逻辑位，穿透实例 `instb` 必须暴露 `i_ft_insta_a_DATA` 和 `o_ft_insta_a_DATA`。
    - **说明**：基于现有 IP-XACT bus map，物理验证需独立进行。设置 `integrate: false` 的实例只能使用其公开端口。

## 时钟方案 (Clock Plan)

工具自动加载项目 `crg/` 目录下的配置，支持逗号或换行符分隔。支持点分路径。
示例：`peri.timer.pclk, peri.wdt.pclk`, `top_cfg CRG_INSTANCE`。

## 生成说明

所有输入配置（Excel / YAML）在生成前均会进行合法性检查。

## 信号命名规范（不加 `net_` 前缀）

| 信号 | 命名 | 示例 |
|------|------|------|
| 接口网络 | `<inst>_<if>_<logical>` | `cpu0_m_axi_awaddr`、`axi_ic_m_axi0_awaddr` |
| 直连 | `<inst>_<port>` | `glue0_i` |
| 广播 | `<driver_inst>_<driver_port>` | `crg0_rst_sync` |
| top-CSR 绑定 | `<reg>_<field>_<inst>_<port>` | `sys_ctrl_en_uart0_test_en` |
| **top PAD（大写）** | `PAD_<KEY>` | `PAD_GPIO0`（pinmux 端口仍 `pad_gpio0`） |
| 层次穿透 | `connN` / `connN_pt` / `connN_w_<parent>` | `conn0_pt` |

## EDA 目录（workspace.yaml）

| 变量 | 含义 |
|------|------|
| `workspace_dir: ${PWD}` | **workspace 根**（repo 所在），用于展开 filelist 里的 `${workspace_dir}/…` |
| `eda_dir` | **EDA 工作目录**，由 `soc-itg set DIR <path>` 写入；缺省 = workspace 根 |

合并后的 filelist 按「当前 repo + EDA 任务」分类落盘：

```
<eda_dir>/
└── <repo_name>/          # 当前执行命令所在 repo,自动获取
    ├── verdi/filelist.f
    ├── vcs/filelist.f
    └── dc/filelist.f
```

> 各任务目录后续还会 copy 对应 EDA 脚本（verdi.tcl / dc.tcl 等，待做）。

## 仓库结构（每个 repo 统一）

```
<repo>/
├── <repo>_info.yaml      # name / vlnv / flow / filelist
├── soc.yaml              # design: name / dependence / instances / connections / address_map
├── pinmux/  crg/  csr/   # Excel 输入
├── rtl/  glue/  ipxact/  # 输入 RTL / glue / IP-XACT
├── filelist/
├── generated/            # 集成产物(提交)
└── build/                # 中间产物(不上传)
```

## 测试

```bash
source itg_script/env.sh
cd itg_script && .venv/bin/python -m unittest discover -s tests     # 51 用例
```

## 工具目录

（本仓库结构：`itg_script/` 集成脚本 + `itg_demo/` 集成 demo）

```
itg_script/
├── src/soc_itg/
├── model/         IR(Port/Component/SoC/Netlist/topcsr)
├── ipxact/        多版本解析 + 写出(detect / reader / resolve / writer / adapters)
├── design/        soc.yaml 加载、实例树、LCA/路径解析
├── connectivity.py  netlist 构建(interconnection/direct/fanout/concat/tie)
├── hierarchical.py  层次自动穿端口
├── integrate.py   跨 repo 集成排序
├── flow.py        dependence / filelist 聚合 / eda_dir
├── workspace.py   workspace 定位、${PWD} 环境变量
├── checkers/      connectivity / addr / width
├── generators/    top / csr / pinmux / crg / sdc / filelist / ral / regdoc / verify / ipgen
├── crg/           CRG 引擎(parser/model/validate/generate + templates + lib)
├── pinmux/        pinmux Excel reader + 校验
└── cli/           命令行
bin/soc-itg        包装器    env.sh  便捷环境    examples/demo_soc  单元测试用例    tests/
```
