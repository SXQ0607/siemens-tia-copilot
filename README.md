# 博途 AI 副驾 · siemens-tia-copilot

让 AI 直接接入西门子 TIA Portal（V17-V21）干活，而不是查资料。

## 能力
- `tia_detect.py` 一键体检：博途版本 / Openness 用户组 / PLCSIM，缺口给修复命令
- `lad_gen.py` 梯形图生成：需求 JSON → PLCopenML LAD 块 XML，博途直接导入
- `tags_csv.py` 标签表：查重 / 字节区间冲突 / 命名规范 / 合并
- 12 项现场程序自检检查表 + 诊断缓冲区人话解读规则

## 快速开始
```bash
python scripts/tia_detect.py            # 体检
python scripts/lad_gen.py --check       # 生成器自检
```
完整用法见 SKILL.md。

## License
MIT（脚本部分）。TIA Portal 为西门子商标，本项目与西门子无关联。
