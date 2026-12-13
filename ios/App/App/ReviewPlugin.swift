import Capacitor
import StoreKit
import UIKit

/// App Store の評価のお願い（星のダイアログ）を出す。ゲーム側は index.html の window.saunaReview から呼ぶ。
/// 出すかどうかは iOS が決める（1 人につき年 3 回まで。TestFlight 版では出ない）。
@objc(ReviewPlugin)
public class ReviewPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "ReviewPlugin"
    public let jsName = "Review"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "request", returnType: CAPPluginReturnPromise)
    ]

    @objc func request(_ call: CAPPluginCall) {
        DispatchQueue.main.async {
            if let scene = self.bridge?.viewController?.view.window?.windowScene {
                SKStoreReviewController.requestReview(in: scene)
            }
            call.resolve()
        }
    }
}

/// アプリの中に置いたプラグインを Capacitor に登録する。
class MainViewController: CAPBridgeViewController {
    override open func capacitorDidLoad() {
        bridge?.registerPluginInstance(ReviewPlugin())
        bridge?.registerPluginInstance(KeepAwakePlugin())
        bridge?.registerPluginInstance(BackupPlugin())
        bridge?.registerPluginInstance(LinksPlugin())
    }
}
