# 城市十二时辰 · City Shichen

**给我一个城市名，让这座城自己报时。**

在成都，辰时的指针是熊猫爪里的竹子，午时换成火锅里的漏勺，到了申时，又变成一根穿过芙蓉花的蜀绣针。

这是一个面向 AI Agent 的视频制作 Skill。输入城市名，Agent 会查证当地意象、推算日照、设计十二个镜头，配合原创音乐生成一条 24 秒的城市短片。

## 成都十二时辰

<a href="https://cdn.jsdelivr.net/gh/yokel1121/city-shichen@main/examples/chengdu/chengdu.mp4"><img src="https://cdn.jsdelivr.net/gh/yokel1121/city-shichen@main/examples/chengdu/preview.webp" width="100%" alt="成都十二时辰" title="点击播放有声版"></a>

<img src="https://cdn.jsdelivr.net/gh/yokel1121/city-shichen@main/examples/chengdu/twelve-hours.jpg" width="100%" alt="成都十二时辰 · 十二幅分镜">

| 时辰 | 成都意象 | 画面中的指针 |
| --- | --- | --- |
| 子时 23–01 | 锦江廊桥 | 夜色里的金色廊顶 |
| 丑时 01–03 | 深夜串串 | 从红油碗中伸出的竹签 |
| 寅时 03–05 | 宽窄巷子 | 灰瓦之间的石板路 |
| 卯时 05–07 | 担担面 | 搁在碗沿的长筷 |
| 辰时 07–09 | 熊猫食竹 | 爪中竹竿 |
| 巳时 09–11 | 武侯红墙 | 竹影下的墙脊 |
| 午时 11–13 | 麻辣火锅 | 铜漏勺的长柄 |
| 未时 13–15 | 盖碗花茶 | 掺茶的长壶嘴 |
| 申时 15–17 | 芙蓉蜀绣 | 贴着丝线的绣针 |
| 酉时 17–19 | 川剧变脸 | 脸谱旁的折扇 |
| 戌时 19–21 | 锦里灯火 | 一排红灯笼 |
| 亥时 21–23 | 夜游锦江 | 游船身后的水迹 |

### 先关掉扫光，看看还认不认得出指针

<img src="https://cdn.jsdelivr.net/gh/yokel1121/city-shichen@main/examples/chengdu/panda.jpg" width="100%" alt="辰时 · 熊猫食竹">

这张图里，熊猫的前爪正好压在表心。竹竿从爪间伸向右下方的辰时，扫光从握点出发，沿竹身前进。换到其他城市也用同一个判断标准。桥要落在河上，针要穿过绣布，船尾要有水迹。

成都样片使用 AI 生成的艺术化场景。镜头中的时间服务于叙事，不代表景点开放时间或拍摄记录。

## 怎么用

将本仓库放入支持 `SKILL.md` 的 Agent 技能目录，保留 `scripts/`、`agents/` 和 `assets/`。也可以直接将本仓库交给支持执行脚本的 Agent，请它按 [SKILL.md](SKILL.md) 操作。

选中 **城市十二时辰** 后，输入一个城市名即可。

```text
杭州
```

也可以指定季节和偏好。

```text
泉州，突出海丝文化、传统手艺和街巷里的日常生活。
```

Agent 需要能够检索资料、生成图像和音乐、执行 Python 与 FFmpeg。相关服务的账号、权限和费用由使用者自行管理。源码不包含模型、密钥或在线服务额度。

默认交付一条带声 MP4 和一个可编辑的工程包。工程中保留分镜、素材、音乐、预览和渲染代码，可单独修改某个时辰。

## 换一座城，哪些东西会跟着变？

- **选景**　从约 20 个候选中，按地方辨识度、自然指向和时段合理性选 12 个，覆盖至少四类。优先核对文旅资料、博物馆和非遗名录。
- **光线**　结合经纬度、当地时区和日期，计算每个时辰起、中、末的太阳高度。默认取当年 9 月 23 日作为采光参考，可指定日期。
- **指针**　子时位于正上方，此后每次顺时针转 30°。每幅图用两个点描述实物的轴线，渲染器将它对准刻度。人物和建筑优先按目标方向构图。
- **声音**　默认 120 BPM、4/4 拍，每两秒切换一个时辰。检测每个切点附近的重音，允许按帧调整。
- **检查**　分别输出无表盘的景物图和带扫光的成片预览，检查方向、穿模、文字与遮挡。

## 本地开发与渲染

脚本负责计算、校验、预览和编码。查证、选景、图像和配乐由 Agent 配合生成工具完成。单独运行初始化命令只会生成分镜模板。

准备 Python 3.10+、带 libx264 和 AAC 的 FFmpeg、ffprobe 及 Noto Serif CJK Bold 中文字体。在仓库根目录运行以下命令。

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests
S="$PWD"
mkdir -p work/hangzhou
cd work/hangzhou
python "$S/scripts/plan.py" 杭州
```

在 `city.json` 中填入城市经纬度、时区和日期，运行下列命令查看各时辰光线。

```bash
python "$S/scripts/plan.py" --light
```

按 [制作规则](SKILL.md) 完成 12 项分镜，放入对应图片与 `master.wav`。使用较长配乐时，可先[从全曲选段并做换乐预览](SKILL.md#配乐选择与预览)。每次修改配置后都要更新 `board.json`。

```bash
python "$S/scripts/plan.py"
python "$S/scripts/beats.py"
python "$S/scripts/render.py" preview
python "$S/scripts/render.py" inspect 4
python "$S/scripts/render.py" movie
python "$S/scripts/render.py" pack
```

- `preview` 输出 `clean.jpg` 和 `check.jpg`。索引从 0 开始，`inspect 4` 检查辰时的开头、中间和结尾。
- `beats.py` 打印建议的 `cuts`。试听后可将 13 个帧号写入配置顶层，首尾固定为 0 和 720。
- 字体路径不同可设置环境变量 `FONT`。集合字体用 `FONT_INDEX` 选择字形，默认 Noto Serif CJK TTC 的简体中文索引为 2。

## 许可

[MIT](LICENSE) 适用于本项目的代码、技能指令和文档。成都样片与预览图仅供效果展示，未包含在 MIT 授权内。生成新作品时请遵守所用工具与素材的许可。
