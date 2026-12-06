import {pathToFileURL} from 'node:url';
export async function launchBrowser(){
  let library;
  if(process.env.PLAYWRIGHT_MODULE) library=await import(pathToFileURL(process.env.PLAYWRIGHT_MODULE).href);
  else {library=await import('playwright-core');}
  return library.chromium.launch({headless:true,...(process.env.CHROMIUM_PATH ? {executablePath:process.env.CHROMIUM_PATH} : {}),args:['--no-sandbox']});
}
