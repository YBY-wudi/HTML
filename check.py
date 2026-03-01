import pandas as pd
import os
import sys

def check_dependency():
    """检查pandas是否安装，未安装则提示安装命令并退出"""
    try:
        import pandas as pd
        return True
    except ImportError:
        print("⚠️  检测到未安装核心依赖库pandas！")
        print("请在终端执行以下命令安装：")
        print("   pip install pandas")
        print("安装完成后重新运行本程序。")
        sys.exit(1)

def load_csv_file(file_path):
    """
    加载CSV文件，处理常见异常
    :param file_path: 文件路径
    :return: (df, error_msg) - df为DataFrame（失败则None），error_msg为错误信息（成功则空字符串）
    """
    # 检查文件是否存在
    if not os.path.exists(file_path):
        return None, f"错误：文件 {file_path} 不存在！"
    
    # 检查文件是否为空
    if os.path.getsize(file_path) == 0:
        return None, f"错误：文件 {file_path} 是空文件！"
    
    # 尝试读取CSV
    try:
        df = pd.read_csv(file_path)
        return df, ""
    except pd.errors.EmptyDataError:
        return None, f"错误：文件 {file_path} 无有效数据（空CSV）！"
    except pd.errors.ParserError:
        return None, f"错误：文件 {file_path} 不是合法的CSV格式！"
    except Exception as e:
        return None, f"错误：读取文件 {file_path} 失败，原因：{str(e)}"

def check_transcript_file(df, x_col, y_col, gene_col):
    """
    校验原始转录本文件是否包含指定三列
    :param df: 转录本文件的DataFrame
    :param x_col: 用户指定的x列名
    :param y_col: 用户指定的y列名
    :param gene_col: 用户指定的gene列名
    :return: (is_valid, error_msg) - 是否合法、错误信息
    """
    file_columns = df.columns.tolist()
    missing_cols = []
    
    if x_col not in file_columns:
        missing_cols.append(x_col)
    if y_col not in file_columns:
        missing_cols.append(y_col)
    if gene_col not in file_columns:
        missing_cols.append(gene_col)
    
    if missing_cols:
        return False, f"错误：转录本文件缺少指定列！\n缺失列名：{', '.join(missing_cols)}\n文件实际列名：{', '.join(file_columns)}"
    return True, ""

def check_ref_matrix_file(df):
    """
    校验单细胞参考表达矩阵文件规范，并统计x1、x2、y
    :param df: 参考矩阵文件的DataFrame
    :return: (is_valid, error_msg, x1, x2, y) - 是否合法、错误信息、列数x1、列名列表x2、cell_type去重集合y
    """
    x1, x2, y = 0, [], set()
    total_cols = len(df.columns)
    
    # 检查列数至少3列（最后三列需对应ct_idx/cell_type/atlas内容）
    if total_cols < 3:
        return False, f"错误：参考矩阵文件列数不足3列（当前仅{total_cols}列），无法满足最后三列对应ct_idx/cell_type/atlas内容的要求！", x1, x2, y
    
    # 提示最后三列列名规则（不强制名称，仅提示内容对应）
    last_three_cols = df.columns[-3:].tolist()
    print(f"📌 参考矩阵文件最后三列名：{last_three_cols}")
    print("   提示：列名可自定义，但内容需依次对应ct_idx（细胞类型索引）、cell_type（细胞类型名称）、atlas（参考图谱）！")
    
    # 提取最后三列数据（按位置，不按名称）
    ct_idx_series = df.iloc[:, -3]  # 倒数第三列（对应ct_idx内容）
    cell_type_series = df.iloc[:, -2]  # 倒数第二列（对应cell_type内容）
    # atlas_series = df.iloc[:, -1]  # 倒数第一列（对应atlas内容），仅校验存在性，不校验内容
    
    # 检查ct_idx和cell_type是否一一对应
    ct_cell_df = pd.DataFrame({
        "ct_idx": ct_idx_series,
        "cell_type": cell_type_series
    }).drop_duplicates()
    ct_duplicates = ct_cell_df["ct_idx"].duplicated()
    if ct_duplicates.any():
        duplicate_ct = ct_cell_df[ct_duplicates]["ct_idx"].tolist()
        return False, f"错误：最后第三列（ct_idx）与倒数第二列（cell_type）未一一对应！重复的ct_idx值：{duplicate_ct}", x1, x2, y
    
    # 检查ct_idx（倒数第三列）是否从0或1开始（兼容整数/浮点数）
    ct_idx_values = ct_idx_series.unique()
    ct_idx_sorted = sorted(ct_idx_values)
    if not ct_idx_sorted:
        return False, "错误：最后第三列（ct_idx）无有效数据！", x1, x2, y
    
    first_ct_idx = ct_idx_sorted[0]
    if first_ct_idx not in (0, 1, 0.0, 1.0):
        return False, f"错误：最后第三列（ct_idx）应从0或1开始计数，实际起始值为{first_ct_idx}！", x1, x2, y
    
    # 统计x1（第二列开始到倒数第四列的列数）、x2（对应列名）
    if total_cols <= 3:
        x1, x2 = 0, []
    else:
        target_columns = df.columns[1:-3].tolist()  # 第二列（索引1）到倒数第四列（索引-4）
        x1 = len(target_columns)
        x2 = target_columns
    
    # 统计y：cell_type（倒数第二列）去重后的集合
    y = set(cell_type_series.unique())
    
    return True, "", x1, x2, y

def check_marker_gene_file(df, x1, x2, y, file_type):
    """
    校验阳/阴性标记基因文件规范
    :param df: 标记基因文件的DataFrame
    :param x1: 参考矩阵统计的列数
    :param x2: 参考矩阵统计的列名列表
    :param y: 参考矩阵统计的cell_type去重集合
    :param file_type: 文件类型（"阳性" / "阴性"）
    :return: (is_valid, error_msg) - 是否合法、错误信息
    """
    # 检查列规则：第二列开始的列数/列名匹配x1/x2
    marker_cols = df.columns[1:].tolist()  # 第二列开始的列名
    marker_col_count = len(marker_cols)
    
    if marker_col_count != x1:
        return False, f"错误：{file_type}标记基因文件第二列开始的列数不符合要求！\n预期：{x1}列\n实际：{marker_col_count}列"
    
    if marker_cols != x2:
        return False, f"错误：{file_type}标记基因文件第二列开始的列名不符合要求！\n预期：{x2}\n实际：{marker_cols}"
    
    # 检查行规则：第二行开始的行名（第一列值）无重复、匹配y
    if len(df) < 2:
        return False, f"错误：{file_type}标记基因文件无有效行数据（至少需要2行）！"
    
    marker_rownames = df.iloc[1:, 0].tolist()  # 第二行开始的第一列值（行名）
    
    # 检查行名重复
    if len(marker_rownames) != len(set(marker_rownames)):
        duplicate_rownames = list(set([n for n in marker_rownames if marker_rownames.count(n) > 1]))
        return False, f"错误：{file_type}标记基因文件第二行开始的行名存在重复！重复行名：{duplicate_rownames}"
    
    # 检查行名匹配y（cell_type集合）
    marker_rownames_set = set(marker_rownames)
    mismatch_rownames = marker_rownames_set - y
    if mismatch_rownames:
        return False, f"错误：{file_type}标记基因文件第二行开始的行名与参考矩阵的cell_type不匹配！\n不匹配行名：{mismatch_rownames}\n参考cell_type集合：{y}"
    
    return True, ""

def main():
    # 第一步：检查并提示依赖安装
    check_dependency()
    print("===== 文件规范校验程序 =====")
    print("🔍 程序将逐一引导你输入文件路径，并校验格式规范\n")
    
    # 第二步：处理原始转录本文件
    print("【第一步：校验原始转录本文件】")
    fp_transcripts = input("请输入原始转录本CSV文件的完整路径：").strip()
    df_trans, err = load_csv_file(fp_transcripts)
    if err:
        print(err)
        return
    
    # 输入指定列名
    x_col = input("请输入x_col对应的列名：").strip()
    y_col = input("请输入y_col对应的列名：").strip()
    gene_col = input("请输入gene_col对应的列名：").strip()
    
    # 校验转录本文件
    trans_valid, trans_err = check_transcript_file(df_trans, x_col, y_col, gene_col)
    if not trans_valid:
        print(trans_err)
        return
    print("✅ 原始转录本文件校验通过！\n")
    
    # 第三步：处理参考表达矩阵文件
    print("【第二步：校验单细胞参考表达矩阵文件】")
    fp_ref = input("请输入单细胞参考表达矩阵CSV文件的完整路径：").strip()
    df_ref, err = load_csv_file(fp_ref)
    if err:
        print(err)
        return
    
    # 校验参考矩阵文件
    ref_valid, ref_err, x1, x2, y = check_ref_matrix_file(df_ref)
    if not ref_valid:
        print(ref_err)
        return
    print(f"✅ 参考表达矩阵文件校验通过！")
    print(f"   统计结果：x1={x1}（目标列数），x2={x2}（目标列名），y={y}（cell_type去重集合）\n")
    
    # 第四步：处理阳性标记基因文件
    print("【第三步：校验阳性标记基因文件】")
    fp_pos = input("请输入阳性标记基因CSV文件的完整路径：").strip()
    df_pos, err = load_csv_file(fp_pos)
    if err:
        print(err)
        return
    
    pos_valid, pos_err = check_marker_gene_file(df_pos, x1, x2, y, "阳性")
    if not pos_valid:
        print(pos_err)
        return
    print("✅ 阳性标记基因文件校验通过！\n")
    
    # 第五步：处理阴性标记基因文件
    print("【第四步：校验阴性标记基因文件】")
    fp_neg = input("请输入阴性标记基因CSV文件的完整路径：").strip()
    df_neg, err = load_csv_file(fp_neg)
    if err:
        print(err)
        return
    
    neg_valid, neg_err = check_marker_gene_file(df_neg, x1, x2, y, "阴性")
    if not neg_valid:
        print(neg_err)
        return
    print("✅ 阴性标记基因文件校验通过！\n")
    
    print("🎉 所有文件均符合规范，校验完成！")

if __name__ == "__main__":
    main()