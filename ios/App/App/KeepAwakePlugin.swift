import Capacitor
import UIKit

/// 遊んでいる間、画面が自動で消えないようにする（経営 → その他 →「画面を消さない」）。
/// ゲーム側は index.html の window.saunaKeepAwake から呼ぶ。アプリを閉じれば iOS の設定どおりにもどる。
@objc(KeepAwakePlugin)
public class KeepAwakePlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "KeepAwakePlugin"
    public let jsName = "KeepAwake"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "set", returnType: CAPPluginReturnPromise)
    ]

    @objc func set(_ call: CAPPluginCall) {
        let on = call.getBool("on") ?? false
        DispatchQueue.main.async {
            UIApplication.shared.isIdleTimerDisabled = on
            call.resolve()
        }
    }
}
