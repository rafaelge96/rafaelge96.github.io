import PDFKit
import AppKit
let args = CommandLine.arguments
let doc = PDFDocument(url: URL(fileURLWithPath: args[1]))!
let out = args[2]
let scale: CGFloat = args.count > 3 ? CGFloat(Double(args[3])!) : 1.0
print("pages", doc.pageCount, doc.page(at: 0)!.bounds(for: .mediaBox))
for i in 0..<doc.pageCount {
  let p = doc.page(at: i)!
  let b = p.bounds(for: .mediaBox)
  let img = NSImage(size: NSSize(width: b.width*scale, height: b.height*scale))
  img.lockFocus()
  NSColor.white.set(); NSRect(x:0,y:0,width:b.width*scale,height:b.height*scale).fill()
  let ctx = NSGraphicsContext.current!.cgContext
  ctx.scaleBy(x: scale, y: scale)
  p.draw(with: .mediaBox, to: ctx)
  img.unlockFocus()
  let rep = NSBitmapImageRep(data: img.tiffRepresentation!)!
  try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: "\(out)/p\(String(format: "%02d", i+1)).png"))
}
