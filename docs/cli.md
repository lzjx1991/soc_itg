# soc-itg 命令设计

> 所有命令带 `soc-itg` 前缀。flow / create 等实现对多项目共享，封装在工具内（公共库）。
> 所有命令支持 `-C <工程目录>`（缺省 `.`）。

## 1. 运行上下文

- 命令在**某个 repo 目录下**执行（cwd = 当前 repo）。
- 工具向上找到 **workspace（superproject）**，取得所有**平级 sibling repo** 作为依赖池。
- 无 `--repo`；要操作哪个 repo 就 `cd` 进去。
- 目标 top：`--top <design>`（`soc.yaml` 的 `design.name`），不写用 `default_top`。

## 2. 仓库创建：`create`

```bash
# 1) 创建 top 的 project repo(workspace / superproject)
soc-itg create --prj <project_name>

# 2) 创建子 repo,并加入 project 作为 submodule + 初始化
soc-itg create --prj <project_name> --sub <repo_name> --init
```

行为：
- `--prj P`：创建项目 `P`；初始化 workspace 容器结构（`workspace.yaml`：name / default_top / repos、`.gitignore`）；初始提交 + push。
- `--prj P --sub S --init`：创建子 repo `S`（按 `repository.md` 脚手架化 + push）；在 `P` 里 `git submodule add S`；`git submodule update --init`。

选项：

| 选项 | 说明 |
|------|------|
| `--prj <name>` | project（workspace）名 |
| `--sub <name>` | 子 repo 名（可选） |
| `--init` | 添加后执行 `git submodule update --init` |
| `--no-git` | 只本地脚手架，不建远端 / 不 push |

## 3. 主命令：`itg`（集成入口）

```bash
soc-itg itg [--top <design>]
```

- 单一集成入口；从 `--top` 起解析实例树。
- 按 `soc.yaml` 的 `dependence`（依赖顺序）+ 实例 `integrate` 标志：
  - `true` → 递归在该子 repo 目录集成；
  - `false` → 用其现成 `ipxact/*.xml`。
- **自底向上**；产物写各自 repo 的 `generated/`。

每个 repo 依次执行的阶段（单步命令同序列）：

```
parse → assemble → pinmux → topcsr → crg → check → connect → generate → filelist → hier
```

某阶段无对应输入（如无 `crg/*.xlsx`）时自动跳过。

## 4. 子阶段命令（保留，调试/单步）

在当前 repo 上执行：

| 命令 | 作用 | 读写 |
|------|------|------|
| `parse` | IP-XACT → 归一 | `ipxact/`、`*/ipxact/*.xml` → `build/ipdb.json` |
| `assemble` | 组装 SoC 模型 | `ipdb.json`+`soc.yaml` → `build/soc.json` |
| `pinmux` | pinmux 模型 | `pinmux/*.xlsx` → `build/pinmux.json` |
| `topcsr` | 顶层寄存器 | `csr/*.xlsx` → `build/topcsr.json` |
| `crg [--tb]` | CRG 模型 | `crg/*.xlsx` → `build/crg.json` + `generated/crg/` |
| `check` | 完整性/地址/位宽 | `soc.json` → `build/findings.json` |
| `connect` | 连接/netlist | 上述 → `build/connectivity.json` |
| `generate -g <gen>` | 生成产物 | → `generated/**` |
| `build [-g] [--fail-on-error]` | 单 repo 一键串联 | parse→assemble→check→generate |
| `filelist` | 生成并回写 filelist | `generated/filelist/{sim,syn,fpga}.f` + `<repo>_info.yaml` |
| `hier` | 层次 RTL（自动穿端口） | → `generated/rtl/<inst>_hier.v` |

`generate -g`：`top / csr / pinmux / sdc / ral / docs / verify / all`。

`filelist` 把本 repo 的 RTL 路径写成 `${workspace_dir}/…` 形式，便于跨机/跨目录复用。

## 5. 信息

| 命令 | 作用 |
|------|------|
| `soc-itg status` | workspace / repo / default_top / 集成状态 |
| `soc-itg repos` | 列出所有 repo + integrate 状态 |
| `soc-itg tops` | 列出可用 top |

## 6. 自研 IP：`ipgen`

| 命令 | 作用 |
|------|------|
| `soc-itg ipgen --top <ip> --regs <xlsx> [--vlnv <v>]` | 寄存器 Excel + RTL 端口 → IP-XACT（含 APB 接口推断） |

## 7. EDA 目录：`set`

```bash
soc-itg set DIR <path>
```

- 把 `<path>` 写入 `workspace.yaml` 的 **`eda_dir`**（EDA 工具工作目录），目录不存在会自动创建。
- 与 `workspace_dir` 不同：`workspace_dir` = workspace 根（repo 所在，用 `${PWD}`）；`eda_dir` = EDA 运行/输出目录。
- 未设置时，`eda_dir` 缺省 = workspace 根。

## 8. EDA flow

| 命令 | 作用 |
|------|------|
| `soc-itg verdi [--top ..] [--com] [--no-run]` | 聚合 filelist → `<eda_dir>/<repo>/verdi/filelist.f`；`--com` 先做**批处理编译**，默认再**启动 GUI**；`--no-run` 不开 GUI |
| `soc-itg vcs [--top ..] [--no-run]` | 聚合 filelist → `<eda_dir>/<repo>/vcs/filelist.f`，并**执行 VCS 编译**（产出 `simv`；`--no-run` 只生成） |
| `soc-itg dc --top [..]` | 聚合 filelist → `<eda_dir>/<repo>/dc/filelist.f` |
| `soc-itg flow <syn\|cdc_check\|upf_check\|lint_check\|sdc_check> [--top]` | 按 `<repo>_info.yaml` 跑对应 flow（当前 dry-run） |

行为：
- `<repo>` = 当前执行命令所在 repo 名，自动获取；任务目录不存在会自动创建。
- 聚合按 `soc.yaml` 的 `dependence` 顺序展开各 repo 的 `<repo>_info.yaml` filelist；
  `verdi/vcs` 取 sim 类，`dc` 取 syn 类；展开 `${workspace_dir}`。
- 合并内容：`+incdir+…`、`+define+…`、源文件路径。
- `verdi` 默认在该任务目录后台启动 `verdi -sv -f filelist.f [-top <top>]`，日志写 `verdi.log`；
  找不到 `verdi`（未 `source env.sh` / 未 `module load verdi`）或无 `DISPLAY` 时只生成 filelist 并给出提示。
- `verdi --com` 先执行批处理编译 `verdi -batch -nologo -sv -f filelist.f [-top <top>]`（无需 DISPLAY），
  依据返回码 + `verdiLog/compiler.log` 中 `*Error*` 行数判定成败；有错误则返回非 0 且不再打开 GUI。
  `verdi --com --no-run` = 只做编译，适合无显示环境 / CI。
- `vcs` 默认在该任务目录执行
  `vcs -full64 -sverilog -timescale=1ns/1ps -f filelist.f [-top <top>] -l comp.log -o simv`，
  日志 `comp.log`；`simv` 生成且返回码为 0 视为成功，否则返回非 0。找不到 `vcs` 时只生成 filelist。
- 后续会在各任务目录 copy 对应 EDA 脚本（verdi.tcl / dc.tcl 等，待做）。

手动编译（VCS，已验证）：

```bash
soc-itg vcs --top itg_demo_top            # 先生成 <eda_dir>/<repo>/vcs/filelist.f
cd <eda_dir>/<repo>/vcs
vcs -full64 -sverilog -timescale=1ns/1ps -f filelist.f -top itg_demo_top -l comp.log -o simv
./simv                                    # 运行(需自行提供 TB/激励)
```

需要调试波形/Verdi 交互时加 `-debug_access+all -kdb`，并用 `-debug_region+cell+encrypt` 之类按需裁剪。

> flow 的脚本/工具适配（Tcl driver、tool 封装、parser）是 `soc-itg` 工具的**公共库**，多项目共享，不放进项目 repo；项目只提供 `<repo>_info.yaml`。

## 9. 其他

| 命令 | 作用 |
|------|------|
| `soc-itg release --version <v>` | 打包发布（`generated/**` + `soc.json` → `release/<ver>/`） |
| `soc-itg deps` | 依赖管理 |
| `soc-itg clean` | 清 `build/`（临时产物） |

## 10. 典型流程

```bash
# 创建 workspace 与子 repo
soc-itg create --prj my_soc
soc-itg create --prj my_soc --sub repo_cpu --init
soc-itg create --prj my_soc --sub repo_uart --init

# 设 EDA 工作目录(可选)
cd my_soc && soc-itg set DIR $PWD/eda_work

# 集成(在某 repo 下)
cd repo_top
soc-itg itg --top my_top

# 聚合 filelist / 跑 flow
soc-itg verdi --top my_top
soc-itg dc --top my_top
soc-itg flow syn --top my_top
```
