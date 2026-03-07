软件的介绍
BIDCell软件能精准分割细胞并将转录本分配到对应细胞

下载并配置软件：
软件来源：https://github.com/SydneyBioX/BIDCell
#我的示例数据：https://db.cngb.org/stomics/mosta/download/
Mouse_brain_Adult.tif；Mouse_brain_Adult_GEM_bin1.tsv.gz；
文献：https://doi.org/10.1038/s41467-023-44560-w
安装结束后的代码操作：
#从GitHub下载软件包（可以直接传输文件夹）
git clone https://github.com/SydneyBioX/BIDCell.git
#创建python3.10的虚拟环境（默认conda已下载）
conda create --name bidcell python=3.10
#激活环境（后续每次登录从这一步开始）
conda activate bidcell
#安装必要包（后续登录后不用执行此步骤）
#在 pyproject.toml 第三行空白处加上use_conda = true
python -m pip install pdm -i https://pypi.org/simple/（pdm下载）
pdm install（安装bidcell包）
pip install numpy==1.24.0 -i https://pypi.org/simple/ #只能用老版本的numpy
pdm add imagecodecs==2023.9.4 -i https://pypi.org/simple/  或者conda install -c conda-forge imagecodecs=2023.9.4 -y#可能会遇到某软件失败信息
#conda install cudatoolkit=11.8 cudnn=8.9 -y#若个别包安装失败可以尝试如此
备注（若pdm install报错严重）：
#conda install cudatoolkit=11.8 cudnn=8.9 -y
#pdm fix
#pdm config install.parallel false  pdm config install.no-cache true
#pdm config python.use_venv false   
观察软件目录可以看到如Directory.txt（链接表示）所示：BIDCellModel.py是模型，config.py是参数解释，对于预处理，训练和预测三个阶段影响较大的文件是preannotate.py，train.py，predict.py。

使用软件前的准备
DAPI图片；转录本坐标文件；参考基因文件；阳性基因标记文件；阴性基因标记文件

各文件基本格式
  fp_dapi：如果以向为x轴，向下为y轴建系，转录本坐标对应原图，示例图片高比特深度，普通显示器无法查看
  fp_transcripts: csv格式，关键三列：x_col；y_col；gene_col（列名可以变，但要在yaml中设置），x_col和y_col列数字类型可为浮点型和整型，但被处理时会视为整型，gene_col列可出现同一基因有多个坐标值，这里将所有的唯一gene名组成集合A。
  fp_ref:  不含第一个空，从第一行第二个空开始，是将A中元素作为列名，一一对应，紧接着分别是ct_idx，cell_type，atlas作为后三列，cell_type是细胞类型，这里将其所有集合视为B，中间内容代表对应行列基因在此细胞类型的表达情况，ct_idx列是从0或1开始（示例从0开始）的整型连续数字，代表每一个cell_type的唯一标识，atlas内容为测序平台，值得注意的是这三列必须按顺序放在最后三列。
  fp_pos_markers:  不含第一个空，行名为唯一的细胞类型名B，列名为唯一基因名A，中间部分是0/1。
  fp_neg_markers:  不含第一个空，行名为唯一的细胞类型名B，列名为唯一基因名A，中间部分是0/1。
备注：可以使用我的check.py（用链接表示）来检查文件是否符合规范
（可选）处理图片
#将原图转换为高比特深度
gdal_translate -ot UInt16 -scale 0 255 256 65535  input.tif output.tif
#可视化高比特深度图片
gdal_translate -ot Byte -scale input.tif output.tif

运行步骤：
conda activate bidcell
修改example_small.py和params_small_example.yaml文件参数（我的修改如3.py和50e10000s.yaml（都作为链接展示））
对于每一个参数的详细解释，请参考parameter.md（链接表示）
对于大数据文件一般采用nohup python example_small.py > 1.log 2>&1 &和tail -f 1.log防止退出终端后中断运行。


文件输出一般为以下内容：

文件输出结构如structure.txt（用链接表示），其中很多文件名字可以看出含义，如all_gene_names.txt，同时输出中的tif格式都是高比特深度图片，需要进行转换。
/model_outputs/2026_01_10_08_19_51/test_output/epoch_1_step_60_connected这个目录下的png文件普通查看器能显示，如果数量刚好为n的平方，那么可以用到我的cut.py（用链接表示），输入对应目录和相关参数可以将其拼接成整图。






