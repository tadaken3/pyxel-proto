import Capacitor
import Foundation

/// セーブの控え。ゲームのセーブは WebView の localStorage にあるが、そこは端末の空きが足りないときに
/// iOS が片づけることがある。同じ中身をアプリの書類置き場（Application Support/saves）にも書いておき、
/// localStorage が空になっていたら、起動のときにここから戻す（index.html の window.saunaBackup）。
@objc(BackupPlugin)
public class BackupPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "BackupPlugin"
    public let jsName = "Backup"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "set", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "remove", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "all", returnType: CAPPluginReturnPromise)
    ]

    private let queue = DispatchQueue(label: "sauna.backup")  // 書く順番を守る（古い中身で上書きしない）

    private func folder() throws -> URL {
        let base = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask,
                                               appropriateFor: nil, create: true)
        let dir = base.appendingPathComponent("saves", isDirectory: true)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        return dir
    }

    /// 名前は英数字と _ だけ（ファイル名にそのまま使うので、ほかの場所を指せないようにする）。
    private func file(_ key: String) throws -> URL? {
        let ok = !key.isEmpty && key.count <= 64 && key.allSatisfy { $0.isASCII && ($0.isLetter || $0.isNumber || $0 == "_") }
        guard ok else { return nil }
        return try folder().appendingPathComponent(key + ".json")
    }

    @objc func set(_ call: CAPPluginCall) {
        let key = call.getString("key") ?? ""
        let value = call.getString("value") ?? ""
        queue.async {
            do {
                guard let url = try self.file(key) else { return call.reject("bad key") }
                try Data(value.utf8).write(to: url, options: .atomic)
                call.resolve()
            } catch {
                call.reject("write failed")
            }
        }
    }

    @objc func remove(_ call: CAPPluginCall) {
        let key = call.getString("key") ?? ""
        queue.async {
            do {
                guard let url = try self.file(key) else { return call.reject("bad key") }
                if FileManager.default.fileExists(atPath: url.path) {
                    try FileManager.default.removeItem(at: url)
                }
                call.resolve()
            } catch {
                call.reject("remove failed")
            }
        }
    }

    /// 控えをぜんぶ返す: { items: { 名前: 中身 } }
    @objc func all(_ call: CAPPluginCall) {
        queue.async {
            var items: [String: String] = [:]
            if let dir = try? self.folder(),
               let urls = try? FileManager.default.contentsOfDirectory(at: dir, includingPropertiesForKeys: nil) {
                for url in urls where url.pathExtension == "json" {
                    if let text = try? String(contentsOf: url, encoding: .utf8) {
                        items[url.deletingPathExtension().lastPathComponent] = text
                    }
                }
            }
            call.resolve(["items": items])
        }
    }
}
