import asyncio,sys,json
from playwright.async_api import async_playwright
from PIL import Image
V=json.loads(sys.argv[1]); out=sys.argv[2]; w,h=(960,600)
async def m():
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist']);g=await b.new_page(viewport={'width':w,'height':h})
        g.on('pageerror',lambda e:print('ERREUR',e))
        async def rt(r):
            if 'three.min' in r.request.url: await r.fulfill(path='/home/claude/regie/three.min.js',content_type='text/javascript')
            else: await r.continue_()
        await g.route('**/*',rt)
        await g.goto('file:///home/claude/hall4/index.html');await g.wait_for_function('window.pret',timeout=90000)
        await g.add_style_tag(content='header,#bas,#marche{display:none!important}')
        o=Image.new('RGB',(w*2,h*((len(V)+1)//2)))
        for i,(a,c,f) in enumerate(V):
            u=await g.evaluate(f'(VV.fixe({a},{c},{f}),VV.R.domElement.toDataURL())')
            import base64,io; o.paste(Image.open(io.BytesIO(base64.b64decode(u.split(",")[1]))).convert('RGB').resize((w,h)),(i%2*w,i//2*h))
        o.save(out);await b.close()
asyncio.run(m())
