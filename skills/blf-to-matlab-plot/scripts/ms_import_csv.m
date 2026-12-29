function [inputs, meta, raw] = ms_import_csv(file, timeColumn, secondsPerUnit, stepSeconds, specs, ticksPerSecond)
% CSV -> common causal ZOH grid. specs has Name, Column, Scale, Offset.
% Optional Group shares eligible rows. Optional ValidColumn/ValidValue gates a signal.
% Column and timeColumn accept the exact header or a unique .Suffix or /Suffix.
assert(isfile(file) && ~isempty(specs), 'MS:Input', 'Supply a CSV and signal mapping.');
validateattributes(secondsPerUnit, {'numeric'}, {'scalar','real','finite','positive'});
validateattributes(stepSeconds, {'numeric'}, {'scalar','real','finite','positive'});
if nargin<6, ticksPerSecond = 1e6; end
validateattributes(ticksPerSecond,{'double'},{'positive','scalar','integer','finite'});
stepTicks = round(stepSeconds * ticksPerSecond);
assert(stepTicks > 0 && abs(stepSeconds * ticksPerSecond - stepTicks) < 1e-6, ...
    'MS:Step', 'Use a grid step expressible in integer clock ticks.');
opts = detectImportOptions(file, 'Delimiter', ',', 'VariableNamingRule', 'preserve');
% Some R2020b builds sanitize names during detection despite preserve.
% Parse the physical header, then map it by column to detected import keys.
assert(opts.VariableNamesLine == 1, 'MS:HeaderRow', ...
    'Expected one header on the first CSV line. Normalize the CSV first.');
names = readHeader(file);
importKeys = opts.VariableNames;
assert(numel(names)==numel(importKeys) && all(~cellfun('isempty',names)) && ...
    numel(unique(names))==numel(names), 'MS:Header', 'Empty, duplicate or unmatched CSV headers.');
timeKey = resolveHeader(names, timeColumn);
keys = cell(1, numel(specs));
validKeys = cell(size(keys));
for k = 1:numel(specs)
    keys{k} = resolveHeader(names, specs(k).Column);
    if isfield(specs, 'ValidColumn') && ~isempty(specs(k).ValidColumn)
        validKeys{k} = resolveHeader(names, specs(k).ValidColumn);
    end
end
selected = unique([{timeKey}, keys, validKeys(~cellfun('isempty',validKeys))], 'stable');
[~,selectedColumns] = ismember(selected,names);
opts.SelectedVariableNames = importKeys(selectedColumns);
opts = setvartype(opts, importKeys(selectedColumns), 'double');
raw = readtable(file, opts);
readKeys = raw.Properties.VariableNames;
[known,columns] = ismember(readKeys,names);
if ~all(known) || ~isequal(sort(columns),sort(selectedColumns))
    [known,columns] = ismember(readKeys,importKeys);
end
assert(all(known) && isequal(sort(columns),sort(selectedColumns)), ...
    'MS:Header','Imported headers differ from the selected columns: %s.',strjoin(readKeys,', '));
raw.Properties.VariableNames = names(columns);
ticks = round(raw.(timeKey) * secondsPerUnit * ticksPerSecond);
assert(~isempty(ticks) && all(isfinite(ticks)) && all(abs(ticks) < flintmax) && all(diff(ticks) >= 0), ...
    'MS:Timestamp', 'Time must be finite and monotonic. Check units and counter rollover.');
inputNames = {specs.Name};
assert(all(cellfun(@isvarname, inputNames)) && numel(unique(inputNames)) == numel(inputNames), ...
    'MS:Names', 'Input names must be distinct MATLAB variable names.');

masks = cell(size(specs));
for k = 1:numel(specs)
    masks{k} = isfinite(raw.(keys{k}));
    if ~isempty(validKeys{k})
        masks{k} = masks{k} & raw.(validKeys{k}) == specs(k).ValidValue;
    end
end
rows = cell(size(specs));
for k = 1:numel(specs)
    mask = masks{k};
    if isfield(specs,'Group') && ~isempty(specs(k).Group)
        for j = find(strcmp({specs.Group}, specs(k).Group))
            mask = mask & masks{j};
        end
    end
    eligible = find(mask);
    [~,last] = unique(ticks(eligible),'last');
    rows{k} = eligible(last);
    assert(numel(last) >= 2, 'MS:TooFewFrames', 'Need two distinct valid frames for %s.', specs(k).Name);
end
origin = max(cellfun(@(idx)ticks(idx(1)), rows));
lastTick = min(cellfun(@(idx)ticks(idx(end)), rows));
assert(lastTick - origin >= stepTicks, 'MS:NoOverlap', 'Channels lack a common replay window.');
grid = (0:stepTicks:lastTick-origin)';
t = grid / ticksPerSecond;
meta = struct('file',char(file),'ticksPerSecond',ticksPerSecond, ...
    'originSeconds',origin/ticksPerSecond,'stepSeconds',stepSeconds, ...
    'stopSeconds',t(end),'time',t,'sourceRows',struct(),'ageSeconds',struct(), ...
    'fresh',struct(),'native',struct());
inputs = struct();
for k = 1:numel(specs)
    spec = specs(k);
    idx = rows{k};
    nativeTicks = ticks(idx) - origin;
    value = raw.(keys{k})(idx) * spec.Scale + spec.Offset;
    index = interp1(nativeTicks, (1:numel(idx))', grid, 'previous');
    assert(all(isfinite(index)) && all(isfinite(value)), 'MS:Replay', 'Invalid replay values.');
    inputs.(spec.Name) = setinterpmethod(timeseries(value(index),t,'Name',spec.Name), 'zoh');
    meta.sourceRows.(spec.Name) = idx(index);
    meta.ageSeconds.(spec.Name) = (grid - nativeTicks(index))/ticksPerSecond;
    meta.fresh.(spec.Name) = [true; diff(index) ~= 0];
    meta.native.(spec.Name) = table(nativeTicks/ticksPerSecond,value,idx, ...
        'VariableNames',{'Time_s','Value','SourceRow'});
end
end

function names = readHeader(file)
fid = fopen(file,'rt','n','UTF-8');
assert(fid>=0,'MS:Header','Could not open the CSV header.');
closeFile = onCleanup(@()fclose(fid));
line = fgetl(fid);
assert(ischar(line) && ~isempty(line),'MS:Header','CSV header is empty.');
if line(1)==char(65279), line = line(2:end); end
fields = textscan(line,'%q','Delimiter',',','Whitespace','');
names = fields{1}';
end

function key = resolveHeader(names, requested)
requested = char(requested);
matches = find(strcmp(names,requested));
if isempty(matches)
    matches = find(endsWith(names,['.' requested]) | endsWith(names,['/' requested]));
end
assert(isscalar(matches), 'MS:Header', 'Expected one header for "%s". Available: %s', ...
    requested, strjoin(names,', '));
key = names{matches};
end
