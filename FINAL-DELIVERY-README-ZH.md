# 最终交付说明（提交前必读）

## 已完成

- v3 完整系统：8 张固定图像、6 类变换、真实 MobileNetV3-Small 推理、Top-3、置信度变化、Grad-CAM、会话记录、CSV 导出、技术研究页与反馈工具。
- 可重复技术实验：240 条真实推理、试验级 CSV、汇总 CSV/JSON、3 张统计图和分析结论。
- 软件验证：变换、SUS/知识题、API 工作流、伦理门禁、输入校验和桌面/手机浏览器流程。
- 完整英文毕业论文草稿：DOCX 和 PDF，含声明、摘要、目录、7 章正文、参考文献和 7 个附录。
- 源码提交包：排除虚拟环境、缓存、个人本地数据库和 QA 临时文件。

## 你必须完成的 7 项

1. 在封面及声明页替换 `[STUDENT NAME]`、`[STUDENT NUMBER]`、`[SUPERVISOR NAME]` 和 `[DATE]`。
2. 从 Moodle 获取官方论文模板；如课程要求必须使用，将本文内容迁入该模板并重新核对页数。
3. 对照学校最新规定确认并修改 Generative AI Use Declaration，确保与实际使用和允许范围一致。
4. 阅读全文并确认你理解代码、方法、结果、局限和每一条参考文献；不能未经核对直接以本人名义声明。
5. 不要把 synthetic 或 self-test 数据写成参与者结果。若没有正式伦理流程和真实数据，保留当前“未做人类参与者研究”的写法。
6. 获取、填写并签署单独的 originality form PDF。该签字不能由程序代替。
7. 按学号重命名为 `MSc_project_学号.pdf`、`MSc_project_学号.zip`、`MSc_project_originality_form_学号.pdf` 后再上传。

## 建议与导师确认

- 技术研究范围是否接受“固定小型示范集上的 prediction stability”，而不是 ground-truth accuracy。
- 18 页正文是否满足“约 20 页”的建议；当前完整 PDF 为 32 页，参考文献和附录不计入 30 页正文上限。
- 官方模板、AI 声明、图像许可表述和参与者伦理材料的最终版本。

## 本地运行

在 VS Code 打开项目目录后运行：

```powershell
python -m uvicorn app:app --host 127.0.0.1 --port 8770
```

然后访问 `http://127.0.0.1:8770`。详细依赖与代理错误处理见 `README.md`。

