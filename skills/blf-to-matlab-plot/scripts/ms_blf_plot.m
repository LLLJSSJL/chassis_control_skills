function [frames, report] = ms_blf_plot(blfFile, channel, dbcFile, selection, plots, outDir)
% Decode a BLF and plot native timestamps without a Simulink model.
% selection: see ms_blf_csv. plots: Signals, Labels, Unit, File, optional
% Mode, Window, ValidColumn, ValidValue. Signals use the decoded CSV aliases.
assert(isstruct(plots) && ~isempty(plots),'MS:Plots','Specify at least one plot.');
assert(~isfile(outDir) && ~isfolder(outDir),'MS:Outputs','Use a fresh output directory.');
assert(isfile(blfFile) && isfile(dbcFile),'MS:Input','Check BLF and DBC paths.');
files = string({plots.File});
assert(numel(unique(lower(files)))==numel(files),'MS:FileNames','Duplicate plot names.');
for k = 1:numel(plots)
    p = plots(k);
    assert(isvarname(char(p.File)),'MS:FileName','Use a simple file stem without a path or extension.');
    signals = string(p.Signals);
    assert(~isempty(signals) && numel(unique(signals))==numel(signals) && ...
        numel(signals)==numel(string(p.Labels)),'MS:Labels','One label per distinct signal.');
    if isfield(p,'Window') && ~isempty(p.Window)
        validateattributes(p.Window,{'numeric'},{'real','finite','vector','numel',2,'increasing'});
    end
end
[ok,msg] = mkdir(outDir);
assert(ok,'MS:Outputs','Cannot create output directory: %s',msg);
[frames,report] = ms_blf_csv(blfFile,channel,dbcFile,selection,fullfile(outDir,'frames.csv'));
writetable(report,fullfile(outDir,'frame_stats.csv'));
decoded = frames.Properties.VariableNames(6:end);
for k = 1:numel(plots)
    p = plots(k);
    names = cellstr(string(p.Signals));
    mode = 'stairs';
    if isfield(p,'Mode') && ~isempty(p.Mode), mode = char(p.Mode); end
    window = [];
    if isfield(p,'Window'), window = p.Window; end
    usable = true(height(frames),1);
    if isfield(p,'ValidColumn') && ~isempty(p.ValidColumn)
        flag = char(p.ValidColumn);
        assert(ismember(flag,decoded) && isfield(p,'ValidValue') && isscalar(p.ValidValue), ...
            'MS:Flag','Specify a decoded validity signal and its valid value.');
        usable = frames.(flag)==p.ValidValue;
    end
    parts = cell(numel(names),1);
    for j = 1:numel(names)
        name = names{j};
        assert(ismember(name,decoded),'MS:Column','Unknown signal alias: %s',name);
        keep = usable & isfinite(frames.(name));
        time = frames.Time_s(keep);
        values = frames.(name)(keep);
        assert(numel(time)>=2,'MS:Data','Need two usable samples for %s.',name);
        if ~isempty(window)
            assert(any(time>=window(1) & time<=window(2)),'MS:Window','No samples in window for %s.',name);
        end
        n = numel(time);
        parts{j} = table(repmat("BLF",n,1),repmat(string(name),n,1),time,values, ...
            'VariableNames',{'Case','Signal','Time_s','Value'});
        fprintf('%s: %d samples, %.9g to %.9g s, maximum gap %.9g s\n', ...
            name,n,time(1),time(end),max(diff(time)));
    end
    ms_plot_runs(vertcat(parts{:}),p.Labels,p.Unit,fullfile(outDir,char(p.File)),window,mode);
end
end
