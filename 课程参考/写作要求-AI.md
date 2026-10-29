# SEMTM0043/42 — 写作与提交要求

两个 Assessment **同一个截止时间**：**1pm Thursday 3rd December 2026**。

| | Assessment 1（Phase 1） | Assessment 2（Phase 2） |
|---|---|---|
| 权重 | **30%**，个人 | **70%**，小组（2 / 3 / 4 人） |
| 篇幅 | **1 页 A4 上限** | **3 页 A4 上限** |
| 必交 ① | 技术报告 | 科学报告 |
| 必交 ② | 你为 StampC3 **独立开发**的测量代码 | 真机 + 数字孪生**两边**的代码 |
| 必交 ③ | 你**独立采集**的原始数据 | 小组采集的原始数据 |
| 缺交后果 | **任一项缺失 = 0 分（按非提交处理）** | 同上 |

**AI 使用**：本单元是 **Category 4 (Integral)** —— 允许、鼓励、并支持你对生成式 AI 的使用做批判性反思；用不用都行。但其他单元的 AI 类别仍然适用。

**第三方库**：没有限制（Arduino 侧和 Processing 侧都行），但**必须明确署名**。
*"Not giving clear attribution constitutes an attempt to claim credit for someone else's work."*

---

# Assessment 1（Phase 1）— 1 页技术报告，个人，30%

报告的主题核心围绕以下问题展开：
**"What is an important part of the robotic system to model?"**

主要需要回答并展示以下三点：

* **Some measurements**（相关测量数据）
* **What do they show?**（这些数据/测量结果说明了什么？）
* **What does it mean for the simulation?**（这对仿真/模拟意味着什么？）

## 结构要求与各部分核心问题

报告需要严格按照以下 **5 个部分**来撰写：

1. **Intro（引言）**
   * 核心问题：*What is your Digital Twin system tasked with doing? [Project Theme]*
   * 要求：说明你的数字孪生系统执行的任务是什么（基于你的**项目主题**）

2. **Implementation（实现/定义）**
   * 核心问题：*What was important to implement/define?*
   * 要求：阐述在构建系统或仿真时，有哪些关键要素/参数是必须去实现或明确定义的

3. **Method（方法）**
   * 核心问题：*How will you measure and compare the real robot and simulation within this task?*
   * 要求：说明在该任务中，你将如何对真实机器人（Real robot）与仿真模型（Simulation）进行测量以及对比

4. **Results（结果）**
   * 核心问题：*What can be understood by reviewing your results?*
   * 要求：分析对比结果，说明从实验/测量数据中得出了什么结论或发现

5. **Conclusions（结论）**
   * 核心问题：*What do the results mean more generally?*
   * 要求：总结这些结果在更泛化/更广泛的层面上具有怎样的意义

## 评分标准没写出来、但会考的三件事

1. **必须挂在小组项目主题下**（spec 原文："in the context of the selected group project"）。
   你要论证的是：这个子系统特性，在你组 Phase 2 那个任务里，**最难建模或最该建模**。
2. **测试条件要反映实际用途**。"Where the project involves different operating conditions,
   the measurements should address the relevant variation." —— 只测一种工况，是 70 分档的坎。
3. **必须交代局限**，并给出一个可检验的适用性检查（Distinction 起）。

### 分数档在看什么（浓缩版）

| 档 | 关键要求 |
|---|---|
| Pass 50–59 | 用相关工况下的测量**正确解释**这个特性；给出数值解释 + 有依据的结论；指出一条测试局限 + 一个对数字孪生的合理启示 |
| Merit 60–69 | 论证测试条件的选择；**解释"观测到的变化（或没有明显效应）"如何决定某个具体模型参数/假设**；承认不确定度和条件边界 |
| Distinction 70–79 | 用**可控对比**评估；判断效应**是否可与测量不确定度区分**；为预期用途论证建模选择；提出一个适用性检验 |
| Exceptional 80+ | 用特别有信息量的测试建立结论**在多大工况范围内成立**；论证数字孪生该表示什么、该简化什么；指出一个有后果的局限或取舍，并说明还需要什么证据 |

---

# Assessment 2（Phase 2）— 3 页科学报告，小组，70%

## 要做什么

用**真机 + 仿真**跑同一个自选任务，构造一个有证据支撑的论证：机器人行为里哪些部分最需要在数字孪生中建模，
以及现实与仿真之间**为什么仍有差异**。

要考察的是**这套 Digital Twin 作为整体好不好用**，不是"仿真能不能完美复刻真机"。

⚠️ **只做真机、或只做仿真，都不合格 —— 两边都必须做。**

## 报告必须写到（spec 原文的四点）

1. **Task** —— 选了哪个任务，以及它为什么是个有用/有意思的研究场景
2. **Methodology** —— 实验怎么设计的、怎么执行的
3. **Results** —— 拿到了什么，这些结果**能支撑什么**
4. **Critical discussion** —— 整场实验的技术局限、不确定度、假设，以及开发过程中的取舍

还要有**足够的技术与方法细节，让别人原则上能复现**。

## 课程的明确态度（别搞反）

> 差异不是"要消除的错误"，而是**考察建模假设、局限和未建模效应的证据**。

- 仿真与真机**高度吻合**，是有意义的结果 —— 但前提是你有足够证据证明它
- 两者**有差异，也不算失败**

"不是要一个漂亮的机器人解决方案"。要的是：提出有意义的问题 → 设计合适的实验 → 采集稳健的数据 →
分析证据 → 用它建立并捍卫结论。

## 评分：三栏，40 / 40 / 20

| 维度 | 权重 | 看什么 |
|---|---|---|
| **Technical Approach & Experimental Method** | 40% | 实现是否恰当；测量、控制变量与对比是否公平 |
| **Analysis & Critical Evaluation** | 40% | 分析是否正确；证据强度；对建模/评估/使用的意义 |
| **Scientific Communication** | 20% | 是否清晰、简洁、可追溯；图和文字是否互相支撑 |

### 分数档在看什么（浓缩版）

| 档 | 关键要求 |
|---|---|
| Pass 50–59 | 聚焦且可回答的问题；技术路线基本站得住；两边在**足够可比的条件下**取证据；说明主要的测量、控制与重复；分析基本正确；结论回答问题并联系预期的用途；指出一个相关的不确定度来源 |
| Merit 60–69 | 实验定义清晰、主要选择有理由；**控制住重要影响因素**，有重复或采样；处理主要测量局限；**校准数据与评估数据明确分开**；考察变异/不确定度及其对结论的影响；**考虑其他可能的解释**，区分"已支持"与"未验证" |
| Distinction 70–79 | 强技术判断；方法提供**公平且有信息量**的测试；控制、重复与参考测量覆盖了**误导性对比的风险**；解释设计取舍；可复现到包含模型设置的层面；批判性地审视方法本身的信息量、不确定度与代表性 |
| Exceptional 80+ | 选择特别有信息量的条件区分影响因素；处理有后果的测量/对比误差；测试相关变化下的稳健性；综合出对建模决策有直接支撑作用的理解；权衡竞争性解释并论证结论的范围与所需后续证据 |

## 小组分 → 个人分（Equity Share）

四个记录点，缺一不可：

| 时间 | 记录 |
|---|---|
| Week 6 | Peer-assessment 1 |
| Week 7–8 | Supervision meeting 1 |
| Week 9–10 | Supervision meeting 2 |
| Week 11 | Peer-assessment 2 |

四条平均后与「理想平均贡献」的差值，用来调整小组分。
**缺席 meeting 且队友无法替你说明贡献 = 记 0%。**
个体分差超过 10%、或有人因此不及格 → 触发 viva。

---

## 出处

- 评分标准原文：`D:\browser\AssessmentSpecification_SEMTM0043.pdf`（第 3–8 页）
- 课程站 Phase 2 教学材料：<https://semtm0043-42.github.io/phase-2.html>
- 各页直链见同目录 [`课程站链接.md`](课程站链接.md)
