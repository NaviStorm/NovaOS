// SPDX-License-Identifier: MIT
// macOS : émet les pages NovaOS QR détectées dans les photos ou films locaux.
import Foundation
import AVFoundation
import Vision
import ImageIO
import CoreImage

// Un seul segment Byte dans les symboles NVP2 (versions >= 10).
// Vision peut refuser une conversion en chaîne des octets non UTF-8.
func binaire(_ code: VNBarcodeObservation) -> Data? {
    let magic = Data("NVP2".utf8)
    if #available(macOS 14, *), let d = code.payloadData, d.starts(with: magic) { return d }
    guard let qr = code.barcodeDescriptor as? CIQRCodeDescriptor, qr.symbolVersion >= 10 else { return nil }
    let b = [UInt8](qr.errorCorrectedPayload)
    guard b.count >= 3, b[0] >> 4 == 4 else { return nil }
    let n = Int(b[0] & 15) * 4096 + Int(b[1]) * 16 + Int(b[2] >> 4)
    guard (53...2302).contains(n), n+3 <= b.count else { return nil }
    let d = Data((0..<n).map { (b[$0+2] << 4) | (b[$0+3] >> 4) })
    return d.starts(with: magic) ? d : nil
}

func lire(_ image: CGImage, orientation: CGImagePropertyOrientation = .up, photo: Bool = false) throws {
    var vues = Set<String>()
    var total = 0
    func scanner(_ vue: CGImage) throws {
        let request = VNDetectBarcodesRequest()
        request.symbologies = [.qr]
        try VNImageRequestHandler(cgImage: vue, orientation: orientation).perform([request])
        for code in request.results ?? [] {
            if let d = binaire(code), (53...2302).contains(d.count) {
                // Hex uniquement dans le tuyau local. Conserver les contradictions.
                total = Int(d[8])*256 + Int(d[9])
                vues.insert("NVP2:" + d.map { String(format: "%02x", $0) }.joined())
            } else if let page = code.payloadStringValue, page.hasPrefix("NVP1:"), page.utf8.count <= 1100 {
                vues.insert(page)
            }
        }
    }
    try scanner(image)
    // Une petite photo ou une planche dense peut tomber sous le seuil Vision.
    // Agrandissement entier local, sans interpolation ni génération de données.
    if photo && (vues.isEmpty || vues.count < total) {
        for k in [2, 3] where max(image.width,image.height)*k <= 4096 {
            let w=image.width*k, h=image.height*k
            guard let ctx=CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w,
                space:CGColorSpaceCreateDeviceGray(),bitmapInfo:CGImageAlphaInfo.none.rawValue) else { continue }
            ctx.interpolationQuality = .none
            ctx.draw(image,in:CGRect(x:0,y:0,width:w,height:h))
            if let vue=ctx.makeImage() { try scanner(vue) }
            if !vues.isEmpty && vues.count >= total { break }
        }
    }
    // Sur une planche prise de face, les bandes blanches séparent les
    // lignes et colonnes. Isoler les symboles que Vision a ignorés en groupe.
    if photo && (vues.isEmpty || vues.count < total) {
        let w=image.width,h=image.height
        if let gris=CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w,
            space:CGColorSpaceCreateDeviceGray(),bitmapInfo:CGImageAlphaInfo.none.rawValue) {
            gris.draw(image,in:CGRect(x:0,y:0,width:w,height:h))
            let p=gris.data!.assumingMemoryBound(to:UInt8.self)
            func bandes(_ limite:Int, _ sombre:(Int)->Bool) -> [Range<Int>] {
                var resultat:[Range<Int>]=[], debut=0
                for i in 0...limite where i==limite || !sombre(i) {
                    if i-debut>=160 { resultat.append(debut..<i) }
                    debut=i+1
                }
                return resultat
            }
            let lignes=bandes(h) { y in (0..<w).contains { x in p[y*w+x]<96 } }
            for ligne in lignes {
                let colonnes=bandes(w) { x in ligne.contains { y in p[y*w+x]<96 } }
                for col in colonnes where abs(col.count-ligne.count)<ligne.count/8 {
                    try autoreleasepool {
                        // Planche rectifiée. Mesurer le premier repère de sept modules,
                        // puis changer le pas entier et la marge pour Vision. Aucun bit
                        // déduit n'est accepté sans vérification du rapport complet.
                        let y=ligne.lowerBound
                        let noir=col.prefix { x in p[y*w+x]<96 }.count
                        let pas=noir/7
                        if pas>0 && noir%7==0 && col.count==ligne.count && col.count%pas==0 {
                            let n=col.count/pas
                            if (21...177).contains(n) && n%4==1 {
                                for taille in [3,5,6] {
                                    let marge=48, cote=n*taille+2*marge
                                    guard let normal=CGContext(data:nil,width:cote,height:cote,bitsPerComponent:8,
                                        bytesPerRow:cote,space:CGColorSpaceCreateDeviceGray(),
                                        bitmapInfo:CGImageAlphaInfo.none.rawValue) else { continue }
                                    let dst=normal.data!.assumingMemoryBound(to:UInt8.self)
                                    dst.update(repeating:255,count:cote*cote)
                                    for j in 0..<n {
                                        for i in 0..<n {
                                            let v=p[(y+j*pas+pas/2)*w+col.lowerBound+i*pas+pas/2]
                                            for t in 0..<taille {
                                                let index=(marge+j*taille+t)*cote+marge+i*taille
                                                dst.advanced(by:index).update(repeating:v,count:taille)
                                            }
                                        }
                                    }
                                    let avant=vues.count
                                    if let vue=normal.makeImage() { try scanner(vue) }
                                    if vues.count>avant { return }
                                }
                            }
                        }
                        let marge=max(8,col.count/29)
                        let cadre=CGRect(x:col.lowerBound-marge,y:ligne.lowerBound-marge,
                                         width:col.count+2*marge,height:ligne.count+2*marge)
                        guard let tuile=image.cropping(to:cadre) else { return }
                        let k=max(1,min(5,1440/max(tuile.width,tuile.height)))
                        let a=tuile.width*k,b=tuile.height*k
                        guard let ctx=CGContext(data:nil,width:a,height:b,bitsPerComponent:8,bytesPerRow:a,
                            space:CGColorSpaceCreateDeviceGray(),bitmapInfo:CGImageAlphaInfo.none.rawValue) else { return }
                        ctx.interpolationQuality = .none
                        ctx.draw(tuile,in:CGRect(x:0,y:0,width:a,height:b))
                        if let vue=ctx.makeImage() { try scanner(vue) }
                    }
                }
            }
        }
    }
    for page in vues.sorted() { print(page) }
}

func parcourir(_ url: URL) throws {
    if let source = CGImageSourceCreateWithURL(url as CFURL, nil),
       let image = CGImageSourceCreateThumbnailAtIndex(source, 0, [
            kCGImageSourceCreateThumbnailFromImageAlways: true,
            kCGImageSourceThumbnailMaxPixelSize: 4096
       ] as CFDictionary) {
        let properties = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [CFString: Any]
        let direction = properties?[kCGImagePropertyOrientation] as? UInt32 ?? 1
        try lire(image, orientation: CGImagePropertyOrientation(rawValue: direction) ?? .up, photo: true)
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
