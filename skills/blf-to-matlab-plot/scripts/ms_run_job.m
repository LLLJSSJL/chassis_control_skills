function ms_run_job(runDir, expectedRelease, job)
% Run a reviewed function handle @(outDir)... in either batch or desktop.
% job runs in function scope. It owns any model settings and base variables it edits.
assert(isa(job,'function_handle'),'MS:Job','Supply a reviewed function handle.');
assert(~isfile(runDir) && ~isfolder(runDir),'MS:Outputs','Use a fresh run directory.');
[ok,msg] = mkdir(runDir);
assert(ok,'MS:Outputs','Cannot create job folder: %s',msg);
oldPath = path;
oldFolder = pwd;
restoreSession = onCleanup(@() restore(oldFolder,oldPath));
mark(runDir,'START',sprintf('%s | %s',version,func2str(job)));
try
    assert(strcmp(version('-release'),expectedRelease),'MS:Release','Wrong MATLAB release.');
    job(runDir);
    mark(runDir,'PASS','Job and its assertions returned successfully.');
catch ex
    mark(runDir,'FAIL',getReport(ex,'extended','hyperlinks','off'));
    rethrow(ex)
end
end

function mark(runDir,state,message)
fid = fopen(fullfile(runDir,'status.log'),'at','n','UTF-8');
assert(fid>=0,'MS:JobLog','Cannot write job status.');
closeLog = onCleanup(@()fclose(fid));
fprintf(fid,'%s %s\n%s\n',datestr(now,31),state,message);
fprintf('%s %s\n',state,message);
end

function restore(folder,oldPath)
cd(folder);
path(oldPath);
end
