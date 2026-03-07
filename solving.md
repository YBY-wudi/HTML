# BIDCell 软件使用指南
## 1. 软件介绍
BIDCell软件能精准分割细胞并将转录本分配到对应细胞。

## 2. 下载并配置软件
- **软件源码**：[https://github.com/SydneyBioX/BIDCell](https://github.com/SydneyBioX/BIDCell)
- **示例数据**：[https://db.cngb.org/stomics/mosta/download/](https://db.cngb.org/stomics/mosta/download/)
  - 核心示例文件：`Mouse_brain_Adult.tif`、`Mouse_brain_Adult_GEM_bin1.tsv.gz`
- **参考文献**：[https://doi.org/10.1038/s41467-023-44560-w](https://doi.org/10.1038/s41467-023-44560-w)

## 3. 安装结束后的代码操作
> 以下命令可直接复制执行，确保已安装conda环境
```bash
# 从GitHub下载软件包（支持直接传输文件夹）
git clone https://github.com/SydneyBioX/BIDCell.git

# 创建python3.10的虚拟环境（默认conda已安装）
conda create --name bidcell python=3.10

# 激活环境（后续每次登录从这一步开始）
conda activate bidcell

# 安装必要包（后续登录后无需重复执行）
# 第一步：修改 pyproject.toml 第三行空白处添加 use_conda = true
# 第二步：安装pdm包管理工具
python -m pip install pdm -i https://pypi.org/simple/

# 第三步：安装bidcell核心包
pdm install

# 第四步：安装指定版本numpy（仅支持1.24.0老版本）
pip install numpy==1.24.0 -i https://pypi.org/simple/
```

若安装失败，可选安装imagecodecs（二选一）
```bash
若安装失败，可选安装imagecodecs（二选一）
pdm add imagecodecs==2023.9.4 -i https://pypi.org/simple/
# 或使用conda安装（推荐解决依赖问题）
conda install -c conda-forge imagecodecs=2023.9.4 -y
```

可选：若个别包安装失败，尝试安装CUDA依赖
```bash
conda install cudatoolkit=11.8 cudnn=8.9 -y
```

备注（若 pdm install 报错严重）
```bash
# 1. 安装CUDA依赖
conda install cudatoolkit=11.8 cudnn=8.9 -y

# 2. 修复pdm依赖问题
pdm fix

# 3. 调整pdm配置（关闭并行安装+禁用缓存）
pdm config install.parallel false
pdm config install.no-cache true

# 4. 禁用虚拟环境依赖
pdm config python.use_venv false
```
## 4. 软件目录说明
软件目录结构可参考 [Directory.txt](Directory.txt)，核心文件说明：
BIDCellModel.py：模型核心文件
config.py：参数解释文件
核心流程文件（影响预处理 / 训练 / 预测）：
preannotate.py（预处理）
train.py（模型训练）
predict.py（结果预测）
## 5. 使用软件前的准备
需准备以下文件：
DAPI 图片
转录本坐标文件
参考基因文件
阳性基因标记文件
阴性基因标记文件
## 6. 各文件基本格式
表格
文件路径	格式说明
fp_dapi	以向右为 x 轴、向下为 y 轴建系，转录本坐标对应原图；示例图片为高比特深度，普通显示器无法直接查看
fp_transcripts	CSV 格式，关键三列：
- x_col/y_col：坐标列（浮点 / 整型，处理时均视为整型）
- gene_col：基因名列（允许同一基因对应多个坐标，所有唯一基因名组成集合 A）
fp_ref	无首行空值，格式要求：
- 列名：集合 A 的基因名 + ct_idx + cell_type + atlas（后三列必须按此顺序放在最后）
- ct_idx：0/1 开始的连续整型（示例从 0 开始），唯一标识细胞类型
- cell_type：细胞类型（所有值组成集合 B）
- atlas：测序平台
- 中间内容：对应基因在该细胞类型的表达情况
fp_pos_markers	无首行空值，行名为集合 B（细胞类型），列名为集合 A（基因名），内容为 0/1
fp_neg_markers	无首行空值，行名为集合 B（细胞类型），列名为集合 A（基因名），内容为 0/1
备注
可使用 [check.py](check.py) 检查文件是否符合上述规范。
## 7. （可选）处理图片
用于转换 / 可视化高比特深度 TIFF 图片（解决全黑 / 显示异常问题）

将8位可视图片转换为高比特深度（UInt16）
```bash
gdal_translate -ot UInt16 -scale 0 255 256 65535  input.tif output.tif
```
将高比特深度图片转换为8位可视格式
```bash
gdal_translate -ot Byte -scale input.tif output.tif
```
## 8. 运行步骤
```bash
运行
# 1. 激活虚拟环境
conda activate bidcell

# 2. 修改核心参数文件（参考我的配置：[3.py](3.py)、[50e10000s.yaml](50e10000s.yaml)）
# 编辑 example_small.py 和 params_small_example.yaml

# 3. 大数据文件后台运行（防止终端退出中断）
nohup python example_small.py > 1.log 2>&1 &
# 实时查看运行日志
tail -f 1.log
```
参数说明
所有参数的详细解释请参考 [parameter.md](parameter.md)。
## 9. 文件输出说明
一般运行日志：[example.log](example.log)。
输出结构:
整体输出结构参考 [structure.txt](structure.txt)，核心文件说明：
all_gene_names.txt：所有基因名清单（文件名自解释）
所有 TIFF 格式输出均为高比特深度图片，需通过第 7 节的命令转换后可视化
特殊文件处理:
路径：/model_outputs/2026_01_10_08_19_51/test_output/epoch_1_step_60_connected
该目录下的 PNG 文件可直接用普通查看器显示；若 PNG 数量为 n²（n 的平方），可使用 [cut.py](cut.py) 拼接为整图（需传入目录路径和相关参数）


