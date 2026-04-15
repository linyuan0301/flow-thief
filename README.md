# 心流窃贼 (flow-thief)

追踪你的注意力被谁偷走——快速记录每一次打断，用数据看清心流杀手。

## 安装

```bash
pip install rich matplotlib
```

## 用法

### 记录一次打断

```bash
python flow_thief.py log
```

进入交互模式，显示当前时间，用数字键选择打断类型：

| 键 | 类型 | 说明 |
|----|------|------|
| 1 | 📱 社交 | 朋友消息、社交媒体 |
| 2 | 🔔 通知 | 邮件、App推送 |
| 3 | 🧠 自我切换 | 走神、突然想刷东西 |
| 4 | 🙋 外部请求 | 同事/家人打扰 |

可选填一句备注，直接回车跳过。

---

### 查看今日统计

```bash
python flow_thief.py stats
```

显示：
- 今日总打断次数
- 各类型次数与占比（带进度条）
- 最高危时段
- 24小时打断密度像素图（⬜🟨🟧🟥）

---

### 生成热力图

```bash
python flow_thief.py heatmap
```

用 matplotlib 生成近 7 天的打断热力图，保存为：

```
~/.flow_thief/heatmap.png
```

X轴为小时（0–23），Y轴为日期，暖色系配色，格子内标注打断次数。

---

### 清空今日记录

```bash
python flow_thief.py clear --confirm
```

仅删除今天的记录，历史数据保留。

---

## 数据存储

所有记录保存在 `~/.flow_thief/log.json`，JSON 格式，可手动查看或备份。

每条记录字段：

```json
{
  "timestamp": "2026-04-15T14:32:01.123456",
  "type": "social",
  "type_label": "📱 社交",
  "note": "看了一眼朋友圈"
}
```
