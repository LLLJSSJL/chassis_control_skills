function [wave, stats, meta] = ms_replay(cfg, outDir)
% Run inside ms_run_job. See references/replay.md for the per-job mapping.
assert(strcmp(version('-release'),cfg.Release),'MS:Release','Unexpected MATLAB release.');
assert(isfolder(outDir) && isempty(dir(fullfile(outDir,'*.csv'))),'MS:Directory','Use a new run directory.');
assert(isvarname(cfg.CopyName),'MS:CopyName','Use an unqualified model name.');
if isfield(cfg,'BLF') && ~isempty(cfg.BLF)
    csvFile = fullfile(outDir,'frames.csv');
    [~,report] = ms_blf_csv(cfg.BLF,cfg.Channel,cfg.DBC,cfg.Messages,csvFile);
    writetable(report,fullfile(outDir,'frame_stats.csv'));
else
    csvFile = cfg.CSV;
end
clockHz = 1e6;
if isfield(cfg,'ClockHz'), clockHz = cfg.ClockHz; end
[vars,meta] = ms_import_csv(csvFile,cfg.TimeColumn,cfg.SecondsPerUnit,cfg.Step,cfg.Signals,clockHz);
keys = fieldnames(vars);
for j = 1:numel(keys)
    key = keys{j};
    ages = meta.ageSeconds.(key);
    fprintf('%s: native %d, max hold %.9g s\n',key,height(meta.native.(key)),max(ages));
    assert(all(ages>=0),'MS:Causality','Future sample used.');
end
if isfield(cfg,'Adapt') && ~isempty(cfg.Adapt)
    vars = cfg.Adapt(vars,meta,outDir);
end
variables = {};
if ~isempty(cfg.Inputs), variables = {cfg.Inputs.Variable}; end
if isfield(cfg,'RootInputs') && ~isempty(cfg.RootInputs)
    variables = [variables {cfg.RootInputs.Variable}];
end
for j = 1:numel(variables)
    v = variables{j};
    assert(isfield(vars,v) && isa(vars.(v),'timeseries'),'MS:Input','Missing timeseries %s.',v);
    ts = vars.(v);
    assert(isequal(ts.Time(:),meta.time) && all(isfinite(ts.Data(:))), ...
        'MS:Input','Check sample grid and data for %s.',v);
end
save(fullfile(outDir,'inputs.mat'),'-struct','vars');
save(fullfile(outDir,'timing.mat'),'meta');
[copyFile,names] = ms_wire_copy(cfg.Model,fullfile(outDir,[cfg.CopyName '.slx']),cfg.Inputs,cfg.Outputs,meta.stopSeconds);
one = struct('Name',cfg.CopyName,'Variables',vars,'StopTime',meta.stopSeconds);
if isfield(cfg,'RootInputs'), one.RootInputs = cfg.RootInputs; end
[wave,stats] = ms_run_cases(copyFile,one,names,fullfile(outDir,'results'),cfg.Release);
for j = 1:numel(cfg.Outputs)
    spec = cfg.Outputs(j);
    if isfield(spec,'Step') && ~isempty(spec.Step)
        dt = spec.Step;
        validateattributes(dt,{'numeric'},{'positive','finite','scalar'});
        t = wave.Time_s(wave.Signal==string(spec.Name));
        tol = max(1e-10,eps(meta.stopSeconds)*16);
        assert(abs(t(1))<=tol && all(abs(diff(t)-dt)<=tol) && ...
            t(end)<=meta.stopSeconds+tol && t(end)+dt>meta.stopSeconds+tol, ...
            'MS:Timing','Check period, offset or early stop for %s.',spec.Name);
    end
end
if isfield(cfg,'Plots')
    for k = 1:numel(cfg.Plots)
        p = cfg.Plots(k);
        [found,order] = ismember(string(p.Signals),string(names));
        assert(all(found) && numel(unique(order))==numel(order),'MS:PlotNames','Check requested signals.');
        pieces = cell(numel(order),1);
        for j = 1:numel(order)
            pieces{j} = wave(wave.Signal==string(names{order(j)}),:);
        end
        ms_plot_runs(vertcat(pieces{:}),p.Labels,p.Unit,fullfile(outDir,p.File),p.Window,p.Mode);
    end
end
disp(stats)
end
