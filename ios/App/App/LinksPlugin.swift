import Capacitor
import UIKit

/// 外のページを開く（経営 → その他 →「お問い合わせ」で LINE を開く）。
/// ゲーム側は index.html の window.saunaOpenUrl から呼ぶ。https のアドレスだけ受けつける。
/// LINE の友だち追加のアドレスは、LINE が入っていれば LINE で、なければ Safari で開く（iOS が決める）。
@objc(LinksPlugin)
public class LinksPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "LinksPlugin"
    public let jsName = "Links"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "open", returnType: CAPPluginReturnPromise)
    ]

    @objc func open(_ call: CAPPluginCall) {
        guard let text = call.getString("url"), let url = URL(string: text), url.scheme == "https" else {
            call.reject("bad url")
            return
        }
        DispatchQueue.main.async {
            UIApplication.shared.open(url, options: [:]) { ok in
                if ok {
                    call.resolve()
                } else {
                    call.reject("open failed")
                }
            }
        }
    }
}
