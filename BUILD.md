# Janfors 2.3.5 构建记录

这份代码保留了本次发行时的分阶段构建方式。运行目录为仓库根目录。仅克隆源码无法生成完整游戏。请自行准备有权使用的输入文件。不同渠道的同名 APK 可能有不同的资源编号和代码布局。

## 开发环境

- Windows、PowerShell 7、JDK 17、Python 3。Python 依赖包括 UnityPy 1.25.2、fonttools 和 unicorn。
- Android SDK 放在相邻路径 `../mc2-android/.tools/sdk`，可按本机布局修改各脚本的路径。使用 platforms/android-37.0、build-tools/37.0.0、cmdline-tools/latest、NDK 29.0.14206865。
- 中文字体读取 `C:/Windows/Fonts/NotoSansSC-VF.ttf`。合包工具为 `out/dt235/rc1/APKEditor-1.4.9.jar`。作者片头路径见 build-rc1.ps1。

## 各阶段的输入与输出

1. 原始 2.3.5 分包放到 `input/DT1-2.3.5-arm64/splits`。包括 Dead_Trigger-2.3.5.apk、config.arm64_v8a.apk、config.xxhdpi.apk 和 UnityDataAssetPack.apk。文件指纹见 tests/offline_manifest.py 的 PINS。
2. tests/offline/compile.py 编译本地 Java 组件，tests/offline_manifest.py 处理分包，tests/edition.py 处理本地场景和中文资源。用各工具的参数和本地签名生成中间分包。tests/offline/prepare-clean.ps1 从 out/dt235/signed43 生成 unsigned44。对齐、签名后放到 out/dt235/signed44。
3. tests/offline/build-rc1.ps1 以新目录为 Output，合包并嵌入片头。将 RC1 产物放到 out/dt235/rc1。build-rc2.ps1 至 build-rc5.ps1 依次处理奖励、成长、结算和首关等改动。
4. 上述后续脚本严格校验上一阶段**完整安装包**的 SHA-256。重新签名或压缩会改变指纹。自行构建时需要核对中间产物的代码、资源和布局后维护自己的指纹记录。请保留输入校验，避免在错误版本上应用固定偏移。tests/sign-dt1.ps1 使用当前 Windows 用户的本地签名，不能生成官方或作者签名。

## 已有对应中间包时复查最后一步

把已校验的 RC4 放到 `out/dt235/rc4/Dead-Trigger-2.3.5-Janfors-RC4-arm64.apk`。最后一步另需 1.8.2 的 application.apk 作为旧图标来源。两个文件的指纹见 tests/offline/round_build.py。

```powershell
pwsh -NoProfile -File tests/offline/build-rc5.ps1 -ClassicApk "D:\inputs\application.apk"
python tests/offline/check_round.py
```

RC5 即最终发行包，正式版仅去掉文件名中的 -RC5。check_round.py 需要 RC4 和 out/dt235/rc5 中的 RC5，并验证预览、实际到账、奖励条件与竞技场次数。

## 单独运行离线组件测试

```powershell
python -m unittest discover -s tests -p "test_offline*.py" -v
```

缺少样本或工具时部分用例会跳过。请核对 skipped 数量。场景验收应使用独立测试环境的新档，分别检查自然播完和长按跳过后是否直接进入治疗教学。
