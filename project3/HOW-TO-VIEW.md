# 怎么看我的博客结果

**Ziyue Zhan（詹梓越）· 学号 2025681022 · 深圳大学人工智能学院 · 人工智能专业 · 大二**

跑起 Django 服务后，浏览器访问 **<http://127.0.0.1:8000/>** 即可看到完整博客
（作者介绍 + 两篇项目文章，样式完整，可登录编辑）。

下面是从零启动到逐条核对的完整走法。

---

## 一、启动（只需一个终端）

```bash
cd C:\Users\LOGO\WorkBuddy\2026-12-10-21-58-20

python manage.py runserver
```

看到这行就成功了：

```
Starting development server at http://127.0.0.1:8000/
```

**如果数据库是空的**（首页显示 "No posts yet"），跑一次初始化：

```bash
python manage.py shell -c "exec(open('seed_data.py', encoding='utf-8').read())"
```

它会创建三个演示账号和两篇项目文章。

> 服务现在已经在跑了，直接跳到第二步即可。

---

## 二、打开

浏览器访问 **<http://127.0.0.1:8000/>**

### 演示账号

| 用户名 | 密码 | 身份 |
|---|---|---|
| `ziyue` | `ziyue-pass-123` | superuser，两篇项目文章的作者 |
| `mina` | `mina-pass-123` | 普通用户 |
| `kai` | `kai-pass-123` | 普通用户，用来演示"改不了别人的文章" |

---

## 三、按作业要求逐条核对

作业一共要求 4 件事，下面每一条都告诉你**点哪里、看什么**。

### ① 首页有作者介绍 + 所有文章按日期列出（第 2 页要求）

打开 <http://127.0.0.1:8000/>

**应该看到**：
- 顶部作者介绍区：**Ziyue Zhan**、"Artificial Intelligence · Shenzhen University"、介绍文字
- 介绍下方四个圆角标签：**Student ID 2025681022**、学院、专业、年级
- 再下方是 "PROJECTS" 列表，2 篇文章，每条都有**标题 + 日期 + 作者名 + 摘要**
- 顺序是**最新在上**
- 每条摘要下面有 **"Read the full write-up →"** 链接

### ② 文章正文任何人不用登录就能读（第 2 页要求）

点任意一篇文章标题 → 进入 `/post/9/` 这样的地址。

**应该看到**：完整正文，包含信息表、结果表、列表、代码块。**右上角导航栏此时显示的是 "Log in"，说明当前是访客身份**——正文照样读得到，这就对了。

### ③ 后台能录入文章（第 2 页要求）

打开 <http://127.0.0.1:8000/admin/>，用 `ziyue` / `ziyue-pass-123` 登录。

**应该看到**：左侧 "BLOGS" 分组下有 **"Blog posts"**。点进去能看到文章列表，表格有 **TITLE、OWNER、DATE ADDED** 三列，右上角还有 **"ADD BLOG POST"** 按钮。

> 这就是作业里说的"创建 Django superuser 并在后台添加文章"。想再添加，点 "ADD BLOG POST"，填标题和正文，owner 选 ziyue，保存即可。

### ④ 三种身份的权限演示（第 4 页要求）

这是作业的核心。用两个浏览器窗口（或一个正常窗口 + 一个无痕窗口）分别操作：

#### 访客（什么都不登录）

| 操作 | 结果 |
|---|---|
| 打开首页、读文章 | ✅ 都能看，全部公开 |
| 点 "New post" 或直接访问 `/post/new/` | ⛔ 跳到登录页，地址栏是 `?next=/post/new/` |
| 访问 `/post/9/edit/` | ⛔ 跳到登录页，地址栏是 `?next=/post/9/edit/` |

**看什么**：地址栏出现了 `login/?next=...`，页面提示 "You need to log in to publish or edit posts. Reading is always open to everyone."——读公开、写要登录。

#### ziyue（登录后）

| 操作 | 结果 |
|---|---|
| 右上角导航栏 | 变成 "New post" + "Signed in as ziyue" + "Log out" |
| 点 "New post"，填标题正文，发布 | ✅ 新文章出现在首页，作者是 ziyue |
| 打开自己文章的 "Edit post" | ✅ 表单里已载入原有标题和正文 |
| 改标题保存 | ✅ **同一篇文章**（URL 不变）显示新标题，作者和日期不变 |

**看什么**：保存后地址仍是同一个 `/post/<id>/`——说明是**更新同一篇文章**，不是新建。

#### kai（另一个账号）

| 操作 | 结果 |
|---|---|
| 登录 kai，打开 ziyue 那篇文章 | ✅ 读得到，但页面提示"该文章属于 ziyue" |
| 手动访问 `/post/9/edit/` | ⛔ **403 Access denied** 页面 |
| 回首页看那篇文章 | ✅ 标题**没有变**——改动被拒绝了 |
| 自己发一篇新文章 | ✅ 正常发布，作者是 kai |

**看什么**：403 页面 + 原文没被改动，两条都满足才算验证通过。

## 四、常见问题

**首页显示 "No posts yet"**
数据库是空的，跑 `python manage.py shell -c "exec(open('seed_data.py', encoding='utf-8').read())"`。

**端口 8000 被占用**
`python manage.py runserver 8001`，然后访问 <http://127.0.0.1:8001/>。

**提示 "no such table: blogs_blogpost"**
没迁移，跑 `python manage.py migrate`。

**样式不生效（页面没颜色）**
用 `python manage.py runserver` 正常启动即可；`--insecure` 参数只在 DEBUG=False 时需要。

**忘了 superuser 密码**
`python manage.py createsuperuser` 重新建一个。

**想改文章内容**
两种方式：
1. **后台改（推荐）**：登录 `/admin/` → Blog posts → 改标题或正文 → 保存
2. **改源码里的初始文章**：编辑 `seed_data.py` 里的 `PROJECT_1` / `PROJECT_2` 两段文字，
   然后重跑 seed 脚本覆盖

**想改作者信息、站点名、页脚**
全在 `Blog/settings.py` 底部的 `BLOG_*` 配置块里，改完刷新页面即可。

---

## 五、验证项目本身是否正常

```bash
python manage.py test
```

10 个测试覆盖作业第 4 页的每一条规则，全过说明实现没问题。
