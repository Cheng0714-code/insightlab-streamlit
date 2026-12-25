# 从 GitHub 部署 InsightLab 到 Streamlit Community Cloud

这份教程按“本地可运行 → 推送到 GitHub → 在 Streamlit Community Cloud 创建公开应用”的顺序操作。不需要服务器、Docker、域名或 API Key。

> **参考实例已上线**：[https://insightlabcheng0714.streamlit.app](https://insightlabcheng0714.streamlit.app)，源码在 [cheng0714-code/insightlab-streamlit](https://github.com/cheng0714-code/insightlab-streamlit)。下面的命令使用占位符，方便你换成自己的 GitHub 用户名和仓库；本次真实部署的参数与验收记录见[第 9 节](#9-本次实际部署记录)。

> 本文参考 Streamlit 官方文档（2026 年访问）：[Deploy your app](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)、[File organization](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/file-organization)、[App dependencies](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies)、[Streamlit Community Cloud status](https://docs.streamlit.io/deploy/streamlit-community-cloud/status)。平台按钮文字可能随版本略有调整，以官方控制台为准。

## 0. 部署前准备

| 需要准备 | 说明 |
| --- | --- |
| GitHub 账号 | 用来保存代码仓库，并登录 Community Cloud。 |
| Git | 用来把本地项目推送到 GitHub。运行 `git --version` 检查；没有时从 [git-scm.com/downloads](https://git-scm.com/downloads) 安装后重新打开终端。 |
| Python 3.11+ | 仅本地验证需要。部署时推荐在 Advanced settings 选 **Python 3.12**。 |
| 本项目文件夹 | 即包含 `app.py`、`requirements.txt`、`insightlab/`、`data/` 的 `insightlab-streamlit` 目录。 |
| 网络与浏览器 | 可以访问 github.com 和 share.streamlit.io。 |

**重要检查**：以下操作要在项目根目录执行；这个目录下能直接看到 `app.py` 和 `requirements.txt`。

```powershell
# Windows PowerShell
Set-Location "D:\work\insightlab-streamlit"
Get-ChildItem app.py, requirements.txt, insightlab, data
```

```bash
# macOS / Linux
cd /你的路径/insightlab-streamlit
ls app.py requirements.txt insightlab data
```

建议先用公开仓库部署。应用没有内置任何密钥，公开仓库只需包含代码、依赖和合成示例数据；`.gitignore` 已排除虚拟环境、缓存、`.tmp/` 与 `.streamlit/secrets.toml`。**不要把真实敏感数据放入仓库。**

## 1. 先在本地确认应用能运行

```powershell
# Windows PowerShell（在项目根目录）
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

```bash
# macOS / Linux（在项目根目录）
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

浏览器打开 `http://localhost:8501`，确认能看到「经营总览」中的销售额、利润、利润率和订单数。按 `Ctrl+C` 停止本地服务。可选：`python -m pytest` 运行完整测试（需先安装 `requirements-dev.txt`）。

本项目已在 Windows + Python 3.14.6、Streamlit 1.58.0 环境通过本地测试。部署推荐 Python 3.12，是因为运行依赖要求 Python ≥ 3.11，且 3.12 是 Community Cloud Advanced settings 的默认选项。`requirements.txt` 已锁定验证过的版本。

## 2. 在 GitHub 创建空仓库

1. 登录 [GitHub](https://github.com/)，点击右上角 **+** → **New repository**。
2. **Repository name** 填写例如 `insightlab-streamlit`。
3. 可见性选择 **Public**（公开）。
4. **不要勾选** “Add a README file”、“Add .gitignore”或“Choose a license”。本项目的这些内容已在本地准备好；创建为空仓库可以让首次推送最顺利。
5. 点击 **Create repository**。创建后的页面会给出一条仓库地址，例如：

   ```text
   https://github.com/你的GitHub用户名/insightlab-streamlit.git
   ```

## 3. 用 Git 提交并推送到 GitHub

首次使用 Git 时，先设置提交者身份（只需一次，换成你自己的名字和邮箱）：

```powershell
git config --global user.name "你的名字"
git config --global user.email "你的GitHub注册邮箱"
```

然后在项目根目录按顺序执行：

```powershell
git init
git branch -M main
git add .
git status                         # 应看到 app.py、requirements.txt、insightlab/、data/ 等文件已暂存
git commit -m "feat: add InsightLab Streamlit analytics workspace"
git remote add origin https://github.com/你的GitHub用户名/insightlab-streamlit.git
git push -u origin main
```

> 如果已经在该目录初始化过 Git，`git init` 可以跳过；如果已有名为 `origin` 的远端，将 `git remote add origin ...` 换成 `git remote set-url origin ...`，或先运行 `git remote -v` 查看。

### 推送时可能要做的验证

- GitHub 可能弹出浏览器要求登录或授权 **Git Credential Manager**，按提示登录即可。
- 若出现 `remote: Support for password authentication was removed`，说明不能使用 GitHub 登录密码作为 Git 密码。请使用浏览器登录/授权，或配置 SSH Key / Personal Access Token；浏览器授权通常最简单。
- 若出现 `rejected ... fetch first` 或提示远端已有提交（通常是创建仓库时误加了 README），先运行：

  ```powershell
  git pull --rebase origin main
  git push -u origin main
  ```

  如果冲突无法解决，最简单的方式是删除该 GitHub 仓库并重新创建一个真正的空仓库，再 `git push -u origin main`。
- 推送后刷新 GitHub 仓库首页，应能看到 `app.py`、`requirements.txt`、`.streamlit/config.toml`、`insightlab` 文件夹与 `.github/workflows/tests.yml`。点开 **Actions** 可以看到测试工作流；它帮助确认依赖在 Linux + Python 3.12 上也能正常工作。

## 4. 在 Streamlit Community Cloud 部署

1. 打开 [share.streamlit.io](https://share.streamlit.io)，点击 **Sign in with GitHub** 登录并授权。如果没有工作区，按页面指引完成初始设置。
2. 在 **Workspace** 点击 **Create app**，在页面中选择 **Yup, I have an app**（部署已有 GitHub 仓库）。也可以粘贴 GitHub 仓库地址；如果控制台要求，请先授权访问该仓库。
3. 填写部署信息：

   | 字段 | 填入的值 | 说明 |
   | --- | --- | --- |
   | Repository | `你的用户名/insightlab-streamlit` | 第 3 步推送的仓库。公开仓库默认可以直接选择。 |
   | Branch | `main` | 如果你用了别的分支，填实际分支。 |
   | Main file path | `app.py` | 必须是仓库根目录的 `app.py`，不是 `insightlab/data.py`。 |
   | App URL | 可留空或自定义子域名 | 最终地址类似 `https://你的名字.streamlit.app`；自定义选项以控制台为准。 |
   | Advanced settings → Python version | **3.12** | 建议显式选择；平台默认通常就是 3.12。 |
   | Advanced settings → Secrets | 留空 | 本项目不需要任何 Secrets。 |

4. 点击 **Deploy**。平台会克隆仓库、安装 `requirements.txt` 并执行入口文件；大多数应用需要几分钟完成首次启动。不要关闭页面，首次安装依赖可能比本地慢。
5. 部署成功后页面会显示应用。打开分享链接，在浏览器无痕窗口试一次，确认使用的是已推送的公开仓库版本。应用加载后应直接显示内置 `retail_sales.csv` 的总览，无需先上传文件。

### 私有仓库（可选，不推荐首次部署使用）

公开仓库无需额外配置。若必须使用私有仓库，仓库管理员需要授权 Streamlit 的 GitHub 访问；按官方文档，私有仓库部署涉及只读 **GitHub Deploy Key** 与额外的 `repo` OAuth 权限。具体以控制台授权提示和 [官方文档](https://docs.streamlit.io/deploy/streamlit-community-cloud/status) 为准。对于这份示例和合成数据，公开仓库更简单。

## 5. 日常更新：改代码后如何重新上线

Streamlit Community Cloud 会监听所连接分支的推送。最常见的工作流：

```powershell
# 在本地修改代码或文档，运行测试后
git status
git add .
git commit -m "docs: explain correlation view"
git push
```

推送完成后，平台通常自动重新运行；源码改动一般较快生效，依赖改动的安装可能需要更长时间。若页面仍是旧版本：

1. 确认推送的是部署所在分支（如 `main`），并且 GitHub 最新 commit 已更新。
2. 打开工作区里的应用管理菜单，查看日志是否正在安装依赖或有报错。
3. 使用 **Reboot app**（重启）后再打开分享链接。官方文档说明应用更新存在频率限制（每分钟最多 5 次），不要连续快速反复推送。

### 更新依赖时

- 修改 `requirements.txt` 后，先在本地重新创建干净虚拟环境安装并跑 `pytest`，再 push。
- **不要随便升级 Streamlit 而不检查界面**：`insightlab/theme.py` 的样式依赖部分 Streamlit DOM 选择器，`requirements.txt` 因此锁定了 `1.58.0`。升级后请重新截图并运行界面测试。
- 如果升级到需要更高 Python 版本的依赖，需要在 Community Cloud 调整 Python 版本；官方文档提到更改 Python 版本通常需要删除并重新部署应用。因此建议保持本项目使用 Python 3.12 + 已锁定的依赖。

### 管理应用

在工作区的应用菜单里可以查看日志、重启（Reboot）或删除应用；公开分享前确认仓库没有敏感信息。应用若接近资源限制或长时间无人访问，平台可能休眠/唤醒，首次访问会重新加载；若卡在启动中，可查看 [Streamlit 服务状态页](https://www.streamlitstatus.com/)（官方状态文档： [status](https://docs.streamlit.io/deploy/streamlit-community-cloud/status)）。具体菜单名称和休眠策略以平台当前界面为准。

## 6. 常见问题排查

| 现象 | 可能原因 | 解决办法 |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'streamlit'` / `openpyxl` | 依赖未安装完或依赖文件位置不对 | 确认 `requirements.txt` 在仓库根目录；查看部署日志中的 pip 错误；点击 Reboot。本项目入口已把自身目录加入 `sys.path`。 |
| `ModuleNotFoundError: No module named 'insightlab'` | 仓库只上传了 `app.py`，漏了 `insightlab/` 包 | GitHub 上确认存在 `insightlab/__init__.py` 和数据模块；重新 `git add .` 提交推送。 |
| `FileNotFoundError: data/retail_sales.csv` | 示例数据未提交，或仓库结构多套了一层 | 确认 GitHub 根目录直接有 `app.py` 和 `data/retail_sales.csv`，不是 `insightlab-streamlit/insightlab-streamlit/app.py` 这种双层目录。修正后重推。 |
| 依赖安装失败 | Python 版本过旧、版本解析冲突或网络瞬时失败 | 选择 Python 3.12，保留仓库提供的锁定 `requirements.txt`；查看日志里首个真正的 pip 错误并 Reboot。可先看 Actions 是否通过。 |
| 页面能开但样式异常 | Streamlit 版本漂移或浏览器缓存 | 确认部署的是锁定版本的 `requirements.txt`；强制刷新页面或换无痕窗口；查看日志确认实际安装的 Streamlit 版本。 |
| 私有仓库显示无法访问 / Repository not found | 没有仓库访问权限或未授权 | 先用公开仓库；若必须私有，确认你是仓库管理员并按控制台提示连接 GitHub 授权/Deploy Key。 |
| 推送成功但线上没变 | 推错分支、还在构建、或触发了更新限流 | 查看应用日志与 GitHub 最新提交，等待构建，必要时 Reboot；确认不是浏览器缓存。 |
| 上传的 Excel 内容没出现 | `.xlsx` 第一个工作表为空，数据在后面的表；或上传失败回退到了示例 | 看侧栏数据源卡是否显示「我的数据」及解析提示/错误；应用只读第一个**非空**工作表，其他表需整理到第一张非空表；旧 `.xls` 请另存为 `.xlsx`。 |
| 上传后提示超过限制或解析失败 | 文件超过 25 MB / 100,000 行，或不是有效表格 | 拆分/抽样；在 Excel 中另存为「CSV UTF-8（逗号分隔）」或标准 `.xlsx`；查看中文错误提示。 |
| 每个人上传的数据能看到吗？ | 应用不会把上传文件持久化写入仓库，但同一个公开链接谁都可以打开 | 每个浏览器会话使用自己的上传内容，通常不会共享给其他用户；不要把敏感文件放在公开演示里。需要登录隔离或私有数据时，应另行加认证与存储方案。 |

### 查看正确日志的位置

只有对 GitHub 仓库有写权限的用户能看到应用日志。在工作区选择对应应用 → 打开管理菜单 → 查看 **Logs**。重点找第一个 `Traceback`、`ModuleNotFoundError` 或 `ERROR: Could not install packages`，而不是最后的通用错误摘要。

## 7. 可选：把 GitHub Actions 测试状态放进 README

推送后打开 GitHub 仓库的 **Actions**，确认 `tests` 工作流在 Ubuntu + Python 3.12 下通过。可复制工作流运行页地址，作为 Markdown 链接写在 README；如果仓库改为其他名字或分支，记得同步更新本文的命令与部署配置。

## 8. 部署后的最小验收清单

- [ ] 无痕窗口打开 `https://<你的子域名>.streamlit.app`，未见异常提示或 Traceback。
- [ ] 总览显示销售额约 **116.8 万**、利润约 **46.2 万**、订单数 **878**。
- [ ] 侧栏能切换到探索分析、相关性洞察、数据质量、明细数据五个页面。
- [ ] 上传一个包含中文的小型 CSV 或 XLSX，能看到数据源卡更新为「我的数据」；再点「恢复内置示例」能回来。
- [ ] 明细页点击「下载当前结果 (CSV)」能下载并用 Excel 正确打开中文。
- [ ] GitHub 仓库为公开且不包含 `.venv/`、`.tmp/`、`.streamlit/secrets.toml`、真实敏感数据。

做到这里，你就完成了从 Streamlit 应用代码 → GitHub 仓库 → Streamlit Community Cloud 公网应用的完整流程。

## 9. 本次实际部署记录

- **GitHub 仓库**：[cheng0714-code/insightlab-streamlit](https://github.com/cheng0714-code/insightlab-streamlit)，公开仓库，代码在 `main` 分支。
- **线上应用**：[https://insightlabcheng0714.streamlit.app](https://insightlabcheng0714.streamlit.app)。
- **官方部署表单**：Repository `cheng0714-code/insightlab-streamlit`；Branch `main`；Main file path `app.py`；App URL `insightlabcheng0714`（尝试带连字符的名称时校验未通过，改用纯小写字母和数字后显示 Domain is available）；Advanced settings 保持默认，未添加 Secrets。
- **结果**：在 Streamlit Community Cloud 官方界面点击 **Deploy** 后跳转到新应用；首次构建完成后，浏览器中已实际加载「InsightLab · 数据分析工作台」的**经营总览**，显示 878 行、15 个字段，销售额约 116.8 万、利润约 46.2 万、订单数 878，随后对公网地址的 HTTP 探测返回 200。
- **以后更新**：在本目录修改、测试、提交后执行 `git push`；Cloud 会跟随 `main` 的推送重新运行。因为这是公开演示实例，请只使用合成或可公开的数据。

> 说明：上面的上线结果来自真实官方界面的部署与观察；应用功能与自动化测试此前已在本地验证。私有仓库、额外访问控制、自定义域名与 Secrets 不属于本次交付范围。
