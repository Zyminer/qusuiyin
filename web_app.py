import streamlit as st
from streamlit_drawable_canvas import st_canvas
from PIL import Image
import numpy as np
import cv2
import io

# --- 页面配置 ---
st.set_page_config(page_title="小久去水印 Web版", page_icon="✨")

st.title("✨ 自修室去水印 V1.0 (网页版)")
st.markdown("上传图片 -> 涂抹水印 -> 点击修复")

# --- 侧边栏配置 ---
st.sidebar.header("工具箱")
brush_size = st.sidebar.slider("画笔大小", 1, 50, 20)
stroke_color = st.sidebar.color_picker("画笔颜色", "#FF0000") # 红色方便看，不影响算法

# --- 1. 上传图片 ---
uploaded_file = st.file_uploader("请选择一张图片:", type=["png", "jpg", "jpeg"])

if uploaded_file is not None:
    # 将上传的文件转为 PIL Image
    image = Image.open(uploaded_file)
    
    # 调整图片大小以适应屏幕 (可选，防止图片过大卡顿)
    # 这里我们为了显示效果，限制一下显示宽度，但处理时尽量用原图逻辑比较复杂
    # Streamlit Canvas 会自动适应宽度
    
    # --- 2. 创建绘图画布 ---
    st.write("👇 **在下方图片上涂抹水印区域：**")
    
    # st_canvas 参数说明：
    # fill_color: 填充颜色 (这里不需要)
    # stroke_width: 画笔粗细
    # stroke_color: 画笔颜色
    # background_image: 底图
    # update_streamlit: 实时更新 (设为True会很卡，设为False只有鼠标松开才更新)
    # height/width: 画布尺寸
    # drawing_mode: 模式 ("freedraw" 自由画笔)
    
    # 计算画布尺寸，保持原图比例
    img_w, img_h = image.size
    # 如果图片太宽，限制显示宽度，高度自适应 (这里简化处理，直接用图片原尺寸或固定尺寸)
    # 为了体验，通常建议最大显示宽度 700px 左右
    canvas_width = 700
    if img_w > canvas_width:
        ratio = canvas_width / img_w
        canvas_height = int(img_h * ratio)
    else:
        canvas_width = img_w
        canvas_height = img_h

    canvas_result = st_canvas(
        fill_color="rgba(255, 165, 0, 0.3)",
        stroke_width=brush_size,
        stroke_color=stroke_color,
        background_image=image,
        update_streamlit=True,
        height=canvas_height,
        width=canvas_width,
        drawing_mode="freedraw",
        key="canvas",
    )

    # --- 3. 处理逻辑 ---
    if st.button("✨ 开始去水印修复"):
        if canvas_result.image_data is not None:
            # canvas_result.image_data 是用户画的那层东西 (RGBA格式)
            # 我们需要把“有颜色的地方”提取出来变成蒙版 (Mask)
            
            # 1. 获取画笔数据的 Alpha 通道 (透明度通道)
            # 只有画过的地方 Alpha > 0
            mask_data = canvas_result.image_data[:, :, 3] 
            
            # 2. 检查是否有涂抹
            if np.sum(mask_data) == 0:
                st.warning("请先在图片上涂抹要去除的区域！")
            else:
                with st.spinner('正在施展魔法...'):
                    # --- 数据转换 ---
                    # 将 PIL 图片转为 OpenCV 格式 (RGB -> BGR)
                    # 注意：Canvas 显示时可能缩放了，我们需要确保 mask 和原图尺寸一致
                    # 简单起见，我们这里处理的是“显示后的图片”尺寸
                    
                    # 为了保证高质量，最好是对原图操作。
                    # 但 Streamlit Canvas 返回的 mask 尺寸是基于 canvas_width/height 的。
                    # 所以我们需要把原图 resize 成 canvas 的尺寸来处理，或者把 mask 放大。
                    # 这里为了代码简单稳定，我们把原图缩放到 canvas 尺寸进行处理。
                    
                    src_img_cv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
                    src_img_cv = cv2.resize(src_img_cv, (canvas_width, canvas_height))
                    
                    # 蒙版也是 uint8
                    mask_cv = mask_data.astype(np.uint8)
                    
                    # 膨胀蒙版
                    kernel = np.ones((3, 3), np.uint8)
                    dilated_mask = cv2.dilate(mask_cv, kernel, iterations=2)
                    
                    # --- 核心算法 ---
                    result = cv2.inpaint(src_img_cv, dilated_mask, 3, cv2.INPAINT_TELEA)
                    
                    # 转回 RGB 供显示
                    result_rgb = cv2.cvtColor(result, cv2.COLOR_BGR2RGB)
                    
                    # --- 4. 显示结果 ---
                    st.success("处理完成！")
                    st.image(result_rgb, caption="修复后的图片")
                    
                    # --- 5. 提供下载 ---
                    result_pil = Image.fromarray(result_rgb)
                    buf = io.BytesIO()
                    result_pil.save(buf, format="JPEG")
                    byte_im = buf.getvalue()
                    
                    st.download_button(
                        label="💾 下载修复后的图片",
                        data=byte_im,
                        file_name="fixed_image.jpg",
                        mime="image/jpeg"
                    )