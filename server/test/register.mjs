// Test-only resolve hook: the browser client (src/net/*.ts) uses extensionless relative imports (Vite /
// bundler style). Node needs the extension, so retry unresolved relative specifiers with ".ts".
import { registerHooks } from 'node:module';

registerHooks({
  resolve(specifier, context, nextResolve) {
    try {
      return nextResolve(specifier, context);
    } catch (e) {
      if ((specifier.startsWith('./') || specifier.startsWith('../')) && !/\.[cm]?[jt]s$/.test(specifier)) {
        return nextResolve(specifier + '.ts', context);
      }
      throw e;
    }
  },
});
