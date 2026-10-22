// Playwright dispatches route callbacks outside the awaiting page action.
// Consume their rejection and deliver a sanitized failure to the owning run.
export function createRouteFailureGuard() {
  let failure, details;
  let signalFailure;
  const failed = new Promise(resolve => { signalFailure = resolve; });
  return {
    wrap(callback) {
      return async (...args) => {
        try { return await callback(...args); }
        catch (error) {
          if (!failure) {
            failure = new Error('Search recovery route callback failed');
            failure.name = 'SearchRecoveryRouteError';
            const names = ['Error', 'TypeError', 'TimeoutError', 'AssertionError'];
            const codes = ['ECONNRESET', 'ECONNREFUSED', 'ETIMEDOUT', 'EPIPE', 'ABORT_ERR'];
            details = { errorName: names.includes(error?.name) ? error.name : 'Error',
              code: codes.includes(error?.code) ? error.code : null };
            signalFailure(failure);
          }
          try { await args[0].abort('failed'); } catch { /* Closing the browser may already have handled this route. */ }
        }
      };
    },
    run(task) {
      // Promise.race also observes any later rejection of the interrupted work.
      return Promise.race([Promise.resolve().then(task), failed.then(error => { throw error; })]);
    },
    throwIfFailed() { if (failure) throw failure; },
    snapshot() { return details ? { ...details } : null; },
  };
}
