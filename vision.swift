import Vision
import Foundation
var rows = [[Any]]()
for (i,p) in CommandLine.arguments.dropFirst().enumerated() {
 autoreleasepool {
 let request = VNRecognizeTextRequest()
 request.recognitionLevel = .accurate
 request.recognitionLanguages = ["zh-Hans","en-US"]
 request.usesLanguageCorrection = false
 request.minimumTextHeight = 0.008
 do {
 try VNImageRequestHandler(url:URL(fileURLWithPath:p),options:[:]).perform([request])
 for obs in request.results ?? [] {
 if let top = obs.topCandidates(1).first {
 let b = obs.boundingBox
 rows.append([i, top.string,top.confidence,b.minX,1-b.maxY,b.width,b.height])
 }
 }
 } catch {exit(2)}
 }
}
FileHandle.standardOutput.write(try! JSONSerialization.data(withJSONObject: rows))
