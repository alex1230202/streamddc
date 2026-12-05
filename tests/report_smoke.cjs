const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const { pathToFileURL } = require('node:url');
const { resolve } = require('node:path');
const assert = require('node:assert/strict');
(async () => {
 const browser = await chromium.launch({headless:true,executablePath:process.env.CHROMIUM,args:['--no-sandbox','--no-zygote','--single-process']});
 try {
  const page=await browser.newPage();
  for (const width of [390,1280]) {
   await page.setViewportSize({width,height:1020});
   await page.goto(pathToFileURL(resolve(process.argv[2])).href);
   assert.equal(await page.locator('svg circle').count(),12);
   assert.match(await page.locator('body').innerText(),/67\.03 MHz/);
   assert.match(await page.locator('body').innerText(),/84\.6 dB/);
   assert.match(await page.locator('body').innerText(),/DSP 乘法器/);
   assert.ok(await page.evaluate(()=>document.body.scrollWidth<=innerWidth));
   if(width===1280&&process.argv[3])await page.screenshot({path:process.argv[3],fullPage:true});
   console.log('PASS Chromium report width '+width);
  }
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
