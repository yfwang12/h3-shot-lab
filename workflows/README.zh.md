# H3 Shot Desk 使用说明

这张画布用于在 ComfyUI 里给游戏预告选镜头。打开左侧的 Shot controls 区域，换参考图、改提示词、固定种子，先导出一采。认可人物、动作与材质后，打开 Refine approved shot? 再排队一次，即可在同一个画布里导出精修版本。

![镜头控制、采样分支与导出的简化接线图](shot-desk-map.png)

## 实际出片

同一张参考图、同一段灯光指令、同一模型组合和种子 41。固定机位下，观察左侧红球的漫反射和右侧金属球移动的高光。下面上下两行分别截取两条视频的第 6、59 和 111 帧。

![材质样片同帧对照](results/material-comparison.jpg)

| 阶段 | 视频尺寸 | ComfyUI 执行耗时 | 执行记录 |
| --- | --- | --- | --- |
| [一采预览](results/material-preview.mp4) | 608 × 352 | 111.67 秒 | 本次队列开始时未命中节点缓存，执行前 6 步 |
| [入选后精修](results/material-refined.mp4) | 896 × 512 | 追加 34.00 秒 | 同会话命中一采节点 25 的缓存，执行放大和后 4 步 |

测试使用 RTX 5090，两条视频均已解码确认 124 帧、24 fps，带 AAC 音轨。耗时取自提交任务的执行开始和成功事件。34.00 秒是缓存命中时的追加开销。材质样例用于核对流程、分辨率和缓存行为，角色表现及不同 LoRA 的偏好需要各自的测试镜头。 [本次运行数据](results/material-run.json)

## 在 ComfyUI 中打开

1. 将 `h3-material-study.png` 复制到 ComfyUI 的 input 文件夹，或在 Reference 节点上传这张图。样板输入包含一颗哑光红球和一颗钢球，便于观察两种材质随光线移动的区别。
2. 将 `H3-Shot-Desk.json` 拖入 ComfyUI。核对 LoadImage 的预览和下方模型选择器。默认宽高 608 × 352，124 帧，24 fps，固定种子 41。
3. 在 Shot direction 写下验收条件。材质测试看红球是否保持哑光、钢球的高光是否随光源移动。用角色设定图时，应写清人物数量、希望发生的动作以及要保持的服装或轮廓。
4. 保持 Refine approved shot? 关闭，点击 Run。先看整体动作，再检查接触、遮挡或高光变化发生的具体帧。成片保存在 ComfyUI 输出目录下的 h3-shot-lab 子目录，文件序号依次增加。
5. 对通过的一采只改 Refine approved shot?，打开后再次 Run。在同一会话且一采缓存仍有效时，二采复用上一次的一采。换提示词、参考图、种子或影响采样的适配器参数会改变上游结果。重启后按完整计算预算。

## 画布里具体设计了什么

| 决策 | 接线与默认值 | 解决的问题 |
| --- | --- | --- |
| 常改项集中放置 | 左上集中参考图、提示词、固定种子、材质与动作 LoRA 强度、精修开关；模型栈下移 | 操作人员换镜头时可以直接看到实际使用的参数 |
| 两条路径共享一采 | 第 25 号节点输出的一采去噪估计接到选择器的预览输入，也接入精修分支；原始 10 步 beta 计划在第 6 步拆开 | 判断动作时可以先跑 6 步，入选镜头再运行后 4 步 |
| 精修按需执行 | 40 号 ComfySwitchNode 只请求被选中的潜变量。30–33 号节点负责拆分、放大、重接与二采 | 在预览模式下可跳过整段精修计算 |
| 音视频同步交付 | 精修支路只将视频潜变量送入 3D 放大器，再与音频潜变量重接，供后 4 步一起采样。两路共用解码器、24 fps 合成和一个 MP4 导出节点 | 切换阶段时沿用同一套音视频导出设置；减少参数配错位置的机会 |
| 对照实验能复现 | Material 0.5、Motion 0 为默认配置。命令行工具直接设置画布上对应的两个控件、种子和阶段 | 同一张设计可以手动创作，也可以生成四个带指纹的实验副本 |

## 运行依赖

本地验证使用 ComfyUI 0.34.2。需要带 MiniMax H3 多参考节点、原生 ComfySwitchNode、LTXV 音视频潜变量拆分与拼接、CreateVideo 和 SaveVideo 的版本。额外节点包为 Comfyui_Minimax_h3_latent_Upscaler。标准 Python 盲评演示可独立运行。

| 加载器 | 需要的文件 |
| --- | --- |
| UNETLoader | minimax_h3_hybrid_fl2va_ref2va_b25-49-int8.safetensors |
| CLIPLoader | qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors |
| VAELoader × 2 | minimax_h3_video_vae_int8_convrot.safetensors、minimax_h3_audio_vae_fp32.safetensors |
| LoraLoaderModelOnly × 3 | minimax_h3_turbo_v4_step600_ema_pruned_comfyui.safetensors、MysticXXX_MMH3-V1.safetensors、wushu_spatial_physics_v2_1000_pruned.safetensors |
| MinimaxH3LatentUpscaler3D | minimax_h3_latent_upscaler_3d_fp16.safetensors |

本画布新增的是节点布局、控制区、按需精修接线与统一导出。扩散模型、LoRA、放大模型和各底层节点使用现有实现。整图采取单张参考图作为演示入口；此前多参考实验的适配方式仍保留在命令行工具中。

从项目根目录用 `python shot_lab.py workflows/H3-Shot-Desk.json runs/material-41 --shot material --seed 41` 生成四组一采配置；用新的输出目录并加 `--stage full` 生成四组精修配置。
