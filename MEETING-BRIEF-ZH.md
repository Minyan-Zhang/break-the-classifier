# 明日 Supervisor Meeting 汇报提纲

## 一句话定位

我的项目是一个面向学生的对抗机器学习教育工具。学生通过拖动小面积遮挡块攻击真实图像分类器，并通过预测变化、置信度变化和反思提示理解模型对局部视觉线索的依赖与脆弱性。

## 建议的 8 分钟汇报顺序

### 1. 先说这两周完成了什么（约 1 分钟）

> Over the last two weeks, I developed the low-fidelity idea into a near-complete second prototype. It now uses a real pretrained MobileNetV3-Small classifier rather than demonstration data. I added four image challenges, three occlusion types, persistent usage logging, a session history, CSV export, a pre/post knowledge test, SUS, and requirement-specific evaluation questions.

需要强调：这次进度不是“多做了几个页面”，而是从概念原型变成了能收集评估证据的研究原型。

### 2. 现场演示主流程（约 2 分钟）

按下面顺序操作：

1. 输入匿名编号，勾选同意，快速展示前测。
2. 进入 Challenge，说明原始 Top-1/Top-3 是真实模型推理。
3. 在猫的眼睛、鼻子或脸部移动遮挡块，点击 Test attack。
4. 指出原预测、当前预测、confidence drop、遮挡面积和成功判据。
5. 打开 Session log，展示尝试已进入 SQLite，并能导出 CSV。
6. 打开 Evaluation，展示后测、SUS 和四类 requirement questions。

演示时可说：

> A successful attack requires both a changed Top-1 prediction and less than ten per cent occluded area. Even when the class does not change, the confidence drop gives the student evidence for comparing positions. I use cautious wording because this test suggests model sensitivity in one attempt; it does not prove a sole causal feature.

### 3. 回答“不同 requirements 为什么需要不同 questions”（约 2 分钟）

不要说“我做了一张问卷”，要说“我建立了 requirement-to-evidence traceability”。

- **Functionality**：看任务是否完成、有没有错误，再问控件是否可靠。
- **Learnability / efficiency**：看第一次得到有效结果的时间、是否需要帮助，再结合相关 SUS 题目。
- **Learning outcome**：比较四个相同概念、不同措辞的前测和后测。
- **Interpretability**：让学生解释 prediction 和 confidence drop，再问反馈是否帮助理解。
- **Data clarity**：检查是否先 consent、是否只用匿名编号，再问学生是否知道记录了什么。
- **Challenge clarity**：直接问什么才算成功攻击，看学生是否同时说出 Top-1 改变和 10% 限制。

可以这样说：

> I realised that SUS alone cannot evaluate every requirement. For example, usability questions cannot demonstrate learning, and a post-test cannot demonstrate data transparency. I therefore mapped each requirement to a behavioural measure, a specific question, and a provisional criterion.

### 4. 说明模拟测试及研究诚信（约 1 分钟）

> Before recruiting students, I ran a scripted synthetic pilot with six defined personas. It exercised the same API, model and database: all six sessions completed, and nineteen attacks were recorded. However, the behaviours, ratings and comments were authored scenarios, so I use this only to validate the pipeline and refine the study design. I will not report it as human-participant evidence.

可以展示但必须加限定词的数字：

- 6/6 个模拟 session 完成全部流程。
- 19 次真实模型攻击全部被日志记录。
- 情境化 SUS 均值 82.1/100。
- 情境化知识增益 +2.17/4。
- 四项需求评分 4.17 到 4.50/5。

这些数字证明“系统和分析流程可以产出数据”，不能证明“真实学生觉得好用”。

### 5. 主动提出下一轮改进（约 1 分钟）

> The walkthrough indicated that a side-by-side comparison of two attempts may improve interpretation. I also identified precise keyboard or numeric patch controls for accessibility, contextual definitions of Top-1 and confidence, a repeated data notice before submission, and filters for a larger attempt log.

### 6. 最后向老师问三个明确问题（约 1 分钟）

1. **Scope**：目前四张图和三种遮挡类型是否足够支撑 formative study，还是要先增加第二类攻击？
2. **Evaluation**：老师是否认可 requirement-question matrix 和暂定判据，尤其是用前后测证明学习结果？
3. **Study readiness**：应该现在开始招募 5-8 名学生，还是先完成 attempt comparison 和键盘定位功能？

英文问法：

> My main decision question is whether this prototype and the requirement-specific evaluation are now sufficient for a small real-student formative study, or whether you would prefer me to implement attempt comparison first.

## 老师可能追问的问题

### 为什么选遮挡攻击？

它直观、可直接操作，学生能看到位置和大小如何改变模型输出；同时不需要先理解梯度或复杂数学，适合教育型原型。它也能产生可记录的参数和结果，便于比较与评估。

### 为什么选择学生作为受众？

系统目标不是帮助安全专家发现新的攻击，而是帮助初学者建立“人类可识别不等于模型稳定”“置信度不等于正确”的基本心智模型。因此交互、反馈和前后测都围绕学生学习设计。

### 遮挡实验能证明什么？

它能证明在给定图像、模型和遮挡参数下，局部信息变化会怎样影响预测，并可比较模型对不同区域的敏感性。它不能单独证明模型内部真正的因果机制，也不能代表所有图像或所有模型。

### 为什么模拟用户不是正式结果？

因为模拟行为和主观评分由研究者预设，没有真实用户的意外行为、理解困难和真实态度。它适合发现流程缺口和测试数据结构，但正式结论必须来自经同意的真实参与者。

### 下一次汇报应该带来什么？

如果老师同意开始真实 formative study，下次应汇报 5-8 名学生的任务完成情况、时间、常见困难、前后测差异、SUS 分布、各 requirement 结果和由此做出的下一轮界面修改。不要只汇报平均分。

## 会前检查

- 打开 `http://127.0.0.1:8770`，确认页面能访问。
- 提前跑一次猫图片攻击，让模型权重和基线已加载，避免现场等待。
- 准备打开 `report/iterative-design-and-evaluation.docx` 的第 3 页 requirement matrix。
- 明确告诉老师 synthetic pilot 不是 human user study。
- 记下老师对招募人数、伦理/consent、第二种攻击和比较功能优先级的决定。
