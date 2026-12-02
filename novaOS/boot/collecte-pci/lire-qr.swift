// SPDX-License-Identifier: MIT
// macOS : émet les pages NovaOS QR détectées dans les photos ou films locaux.
import Foundation
import AVFoundation
import Vision
import ImageIO

func lire(_ image: CGImage, orientation: CGImagePropertyOrientation = .up) throws {
    let request = VNDetectBarcodesRequest()
    request.symbologies = [.qr]
    try VNImageRequestHandler(cgImage: image, orientation: orientation).perform([request])
    for code in request.results ?? [] {
        if let page = code.payloadStringValue, page.hasPrefix("NVP1:") { print(page) }
    }
}

func parcourir(_ url: URL) throws {
    if let source = CGImageSourceCreateWithURL(url as CFURL, nil),
       let image = CGImageSourceCreateImageAtIndex(source, 0, nil) {
        let properties = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [CFString: Any]
        let direction = properties?[kCGImagePropertyOrientation] as? UInt32 ?? 1
        try lire(image, orientation: CGImagePropertyOrientation(rawValue: direction) ?? .up)
        return
    }
    let asset = AVURLAsset(url: url)
    let duration = CMTimeGetSeconds(asset.duration)
    guard duration.isFinite && duration > 0 else { throw CocoaError(.fileReadCorruptFile) }
    let generator = AVAssetImageGenerator(asset: asset)
    generator.appliesPreferredTrackTransform = true
    generator.requestedTimeToleranceBefore = .zero
    generator.requestedTimeToleranceAfter = CMTime(seconds: 0.1, preferredTimescale: 600)
    for t in stride(from: 0.0, to: duration, by: 0.4) {
        try autoreleasepool {
            let time = CMTime(seconds: t, preferredTimescale: 600)
            if let frame = try? generator.copyCGImage(at: time, actualTime: nil) { try lire(frame) }
        }
    }
}
for path in CommandLine.arguments.dropFirst() {
    try parcourir(URL(fileURLWithPath: path))
}
