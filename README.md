# CR3 图片转换器

这是一个 Windows 命令行工具，用来把 Canon `.CR3` RAW 图片转换成高质量的 JPG 或 PNG 图片。

默认输出 JPG，质量为 `95`，并启用自动亮度。这个设置通常更接近相机预览效果，也更适合“尽量一比一还原，同时文件大小不要太夸张”的目标。PNG 也支持，但 PNG 是解码后的无损 RGB 图片，文件可能会比 CR3 大很多。

## 第一次使用

### 1. 打开项目目录

打开 Windows PowerShell，然后进入这个工具所在目录。下面的路径只是示例，请换成你实际下载或克隆项目的位置：

```powershell
cd C:\path\to\cr3-convert
```

也可以在资源管理器里打开项目文件夹，在空白处按住 `Shift` 后右键，选择“在此处打开 PowerShell 窗口”。

### 2. 安装 Python

如果电脑还没有 Python，请安装 Python 3.10 或更新版本。

安装时建议勾选：

```text
Add python.exe to PATH
```

安装完成后，在 PowerShell 里检查：

```powershell
python --version
```

如果 `python` 命令不可用，也可以试：

```powershell
py --version
```

### 3. 安装依赖

在项目目录下运行：

```powershell
python -m pip install -r requirements.txt
```

如果你的电脑使用 `py` 命令启动 Python，则运行：

```powershell
py -m pip install -r requirements.txt
```

依赖说明：

- `rawpy`：读取和解码 CR3 RAW 文件
- `Pillow`：保存 JPG 或 PNG 图片
- `pyinstaller`：可选，用于打包成 `.exe`

## 怎么转换图片

### 转换单张 CR3 为 JPG

```powershell
python .\cr3_convert.py C:\path\to\photos\IMG_0001.CR3
```

转换后的文件会生成在原图片旁边：

```text
C:\path\to\photos\IMG_0001.jpg
```

### 转换单张 CR3 为 PNG

```powershell
python .\cr3_convert.py C:\path\to\photos\IMG_0001.CR3 -f png
```

### 转换整个文件夹

```powershell
python .\cr3_convert.py C:\path\to\photos -o C:\path\to\converted -f jpg -q 95
```

含义：

- `C:\path\to\photos`：CR3 原图所在文件夹
- `-o C:\path\to\converted`：转换后的图片输出到这个文件夹
- `-f jpg`：输出 JPG
- `-q 95`：JPG 质量为 95

### 转换子文件夹里的 CR3

```powershell
python .\cr3_convert.py C:\path\to\photos -o C:\path\to\converted --recursive
```

使用 `--recursive` 时，会递归转换子文件夹里的 CR3。如果同时使用 `-o` 指定输出目录，工具会保留原来的子文件夹结构，避免不同文件夹里的同名照片互相覆盖。

### 遇到错误就停止

默认情况下，批量转换时某一张失败，工具会继续转换后面的图片。

如果希望第一张失败后立刻停止：

```powershell
python .\cr3_convert.py C:\path\to\photos --fail-fast
```

## 参数说明

```text
input_path              CR3 文件路径，或包含 CR3 的文件夹
-o, --output-dir        输出文件夹
-f, --format            输出格式，可选 jpg 或 png，默认 jpg
-q, --quality           JPG 质量，1 到 100，默认 95；PNG 会忽略这个参数
--recursive             递归转换子文件夹
--fail-fast             遇到第一处错误就停止
--no-auto-bright        关闭自动亮度；画面可能更暗，但更接近中性 RAW 渲染
```

查看命令帮助：

```powershell
python .\cr3_convert.py --help
```

## 画质说明

这个工具会尽量保持：

- 原始解码分辨率
- 相机白平衡
- 默认自动亮度，让结果更接近相机预览
- 不缩放
- 不额外锐化
- 不加滤镜或风格效果

如果你觉得转换结果偏暗，请直接使用默认命令，不要加 `--no-auto-bright`。如果你需要更接近中性 RAW 数据、不希望程序自动调整亮度，可以加：

```powershell
python .\cr3_convert.py C:\path\to\photos\IMG_0001.CR3 --no-auto-bright
```

不过 CR3 是 RAW 原始格式，不同软件对同一张 CR3 的解码结果可能略有不同。因此转换后的颜色和亮度可能与 Canon Digital Photo Professional、Lightroom 或 Windows 缩略图有轻微差异。

## 打包成 exe

如果想以后不输入 `python .\cr3_convert.py`，可以打包成 Windows 可执行文件：

```powershell
.\build.ps1
```

打包完成后会生成：

```text
dist\cr3-convert.exe
```

之后可以这样使用：

```powershell
.\dist\cr3-convert.exe C:\path\to\photos -o C:\path\to\converted -f jpg -q 95
```

## 测试

开发或修改代码后，可以运行：

```powershell
python -m unittest discover -s tests -v
```
