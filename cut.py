import os
import re
from PIL import Image
from pathlib import Path

# ===================== 核心工具函数 =====================
def get_user_input():
    """获取用户输入的参数，带默认值和校验"""
    print("===== 图片裁剪拼接工具 =====")
    # 1. 输入目录
    input_dir = input("请输入原始图片目录（默认：/home/benyu/BIDCell/BIDCell/mine/0302d4e5s2000/output/model_outputs/2026_03_02_16_16_29/test_output/epoch_5_step_2000_connected）：").strip()
    if not input_dir:
        input_dir = "/home/benyu/BIDCell/BIDCell/mine/0302d4e5s2000/output/model_outputs/2026_03_02_16_16_29/test_output/epoch_5_step_2000_connected"
    
    # 2. 输出目录
    output_dir = input("请输入结果保存目录（默认：/home/benyu/BIDCell/BIDCell/mine/0302d4e5s2000/photo）：").strip()
    if not output_dir:
        output_dir = "/home/benyu/BIDCell/BIDCell/mine/0302d4e5s2000/photo"
    
    # 3. 拼接边长n（n×n）
    while True:
        n_input = input("请输入拼接网格边长n（n×n，默认4）：").strip()
        if not n_input:
            grid_size = 4
            break
        try:
            grid_size = int(n_input)
            if grid_size > 0:
                break
            else:
                print("错误：n必须是正整数，请重新输入！")
        except ValueError:
            print("错误：n必须是数字，请重新输入！")
    
    # 4. 原图尺寸（x=宽，y=高）
    while True:
        size_input = input("请输入原图尺寸（格式：宽x高，默认2700x900）：").strip()
        if not size_input:
            img_width, img_height = 2700, 900
            break
        try:
            x, y = size_input.split("x")
            img_width = int(x)
            img_height = int(y)
            if img_width > 0 and img_height > 0:
                break
            else:
                print("错误：宽和高必须是正整数，请重新输入！")
        except (ValueError, IndexError):
            print("错误：格式错误，请输入如'2700x900'的格式！")
    
    print(f"\n===== 配置确认 =====")
    print(f"原始图片目录：{input_dir}")
    print(f"结果保存目录：{output_dir}")
    print(f"拼接网格：{grid_size}×{grid_size}")
    print(f"原图尺寸：{img_width}×{img_height}")
    confirm = input("确认配置是否正确？(y/n，默认y)：").strip()
    if confirm.lower() == "n":
        print("请重新运行脚本输入正确配置！")
        exit(0)
    
    return input_dir, output_dir, grid_size, img_width, img_height

def calculate_crop_areas(original_width, original_height):
    """按比例计算裁剪区域坐标（原始基准：2700x900）"""
    # 原始基准坐标（横向、纵向）
    base_coords = {
        "A": (73, 72, 858, 855),
        "B": (957, 72, 1743, 855),
        "C": (1842, 72, 2626, 855)
    }
    # 计算缩放比例
    scale_x = original_width / 2700.0
    scale_y = original_height / 900.0
    
    # 缩放坐标并转为整数（像素必须是整数）
    crop_areas = {}
    for area, (left, upper, right, lower) in base_coords.items():
        new_left = int(round(left * scale_x))
        new_upper = int(round(upper * scale_y))
        new_right = int(round(right * scale_x))
        new_lower = int(round(lower * scale_y))
        crop_areas[area] = (new_left, new_upper, new_right, new_lower)
    
    print(f"\n===== 裁剪区域（按比例缩放后） =====")
    for area, coords in crop_areas.items():
        print(f"{area}区域：{coords}")
    return crop_areas

def parse_filename(filename):
    """解析文件名：第一个数字=行号，第二个数字=列号"""
    match = re.match(r"^(\d+)_(\d+)\.png$", filename)
    if not match:
        raise ValueError(f"文件名{filename}不符合'数字_数字.png'格式")
    row_num = int(match.group(1))  # 第一个数字 → 行号（用于分组）
    col_num = int(match.group(2))  # 第二个数字 → 列号（用于行内排序）
    return row_num, col_num

def crop_image(img_path, crop_area, prefix, output_dir):
    """裁剪图片并保存"""
    try:
        with Image.open(img_path) as img:
            # 验证原图尺寸（提示但不中断）
            img_w, img_h = img.size
            print(f"处理图片：{img_path}（实际尺寸：{img_w}×{img_h}）")
            # 裁剪指定区域
            cropped_img = img.crop(crop_area)
            # 构造新文件名
            filename = os.path.basename(img_path)
            new_filename = f"{prefix}_{filename}"
            save_path = os.path.join(output_dir, new_filename)
            cropped_img.save(save_path)
            return save_path, parse_filename(filename)
    except Exception as e:
        raise ValueError(f"裁剪失败：{str(e)}")

def stitch_images(area, img_group_dict, grid_size, output_path):
    """
    按逻辑拼接n×n网格：
    1. 按行号升序遍历分组
    2. 每行内按列号升序填充n列
    3. 不足n行/n列补白色，超过则忽略
    """
    if not img_group_dict:
        raise ValueError(f"{area}区域无有效图片可拼接")
    
    # 获取示例图片路径（纯路径，非元组）
    first_row_list = next(iter(img_group_dict.values()))
    sample_path = first_row_list[0][1]
    # 获取单张裁剪图尺寸
    with Image.open(sample_path) as sample_img:
        img_w, img_h = sample_img.size
    
    # 创建n×n空白画布（白色背景）
    stitch_w = img_w * grid_size
    stitch_h = img_h * grid_size
    stitch_img = Image.new("RGB", (stitch_w, stitch_h), color=(255, 255, 255))
    
    # 步骤1：按行号升序排序所有行分组（只取前n行）
    sorted_row_nums = sorted(img_group_dict.keys())[:grid_size]
    
    # 步骤2：遍历每一行，填充列
    for grid_row_idx, row_num in enumerate(sorted_row_nums):
        # 该行的所有图片元组，按列号升序排序，只取前n列
        sorted_col_tuples = sorted(img_group_dict[row_num], key=lambda x: x[0])[:grid_size]
        # 提取纯图片路径
        col_img_paths = [tpl[1] for tpl in sorted_col_tuples]
        
        # 步骤3：填充该行的每一列
        for grid_col_idx, img_path in enumerate(col_img_paths):
            x = grid_col_idx * img_w
            y = grid_row_idx * img_h
            with Image.open(img_path) as img:
                stitch_img.paste(img, (x, y))
    
    # 保存拼接图
    stitch_img.save(output_path)
    print(f"✅ {area}区域拼接完成：{output_path}")

# ===================== 主函数 =====================
def main():
    # 第一步：获取用户输入并校验
    INPUT_DIR, OUTPUT_ROOT, GRID_SIZE, IMG_WIDTH, IMG_HEIGHT = get_user_input()
    
    # 第二步：计算缩放后的裁剪区域
    CROP_AREAS = calculate_crop_areas(IMG_WIDTH, IMG_HEIGHT)
    
    # 第三步：创建目录
    temp_dir = os.path.join(OUTPUT_ROOT, "temp_cropped")
    Path(temp_dir).mkdir(parents=True, exist_ok=True)
    Path(OUTPUT_ROOT).mkdir(parents=True, exist_ok=True)

    # 第四步：存储各区域裁剪图：{"A": {行号: [(列号, 图片路径), ...], ...}, ...}
    area_img_groups = {"A": {}, "B": {}, "C": {}}

    # 第五步：遍历裁剪所有png文件，按区域+行号分组
    for filename in os.listdir(INPUT_DIR):
        if not re.match(r"^\d+_\d+\.png$", filename):
            print(f"跳过非目标文件：{filename}")
            continue
        
        img_path = os.path.join(INPUT_DIR, filename)
        for area, crop_coords in CROP_AREAS.items():
            try:
                cropped_path, (row_num, col_num) = crop_image(img_path, crop_coords, area, temp_dir)
                # 按行号分组存储
                if row_num not in area_img_groups[area]:
                    area_img_groups[area][row_num] = []
                area_img_groups[area][row_num].append((col_num, cropped_path))
            except Exception as e:
                print(f"❌ 裁剪{area}区域失败：{e}")
                continue

    # 第六步：按逻辑拼接各区域的n×n整图
    for area, img_group_dict in area_img_groups.items():
        if not img_group_dict:
            print(f"⚠️ {area}区域无有效图片，跳过拼接")
            continue
        
        # 拼接图保存路径（包含n×n标识）
        stitch_path = os.path.join(OUTPUT_ROOT, f"{area}_stitched_{GRID_SIZE}x{GRID_SIZE}.png")
        try:
            stitch_images(area, img_group_dict, GRID_SIZE, stitch_path)
        except Exception as e:
            print(f"❌ {area}区域拼接失败：{e}")
            continue

    # 可选：删除临时文件（不需要则注释）
    # import shutil
    # shutil.rmtree(temp_dir)
    print("\n🎉 所有处理完成！结果已保存至：", OUTPUT_ROOT)

if __name__ == "__main__":
    main()
