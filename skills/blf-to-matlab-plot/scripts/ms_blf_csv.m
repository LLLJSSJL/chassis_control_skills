function [frames, report] = ms_blf_csv(blfFile, channel, dbcFile, selection, csvFile)
% One row per selected CAN frame. Missing fields stay missing across messages.
% selection(k): Message, Signals (cellstr), optional Columns (unique aliases).
assert(isfile(blfFile) && isfile(dbcFile) && ~isempty(selection),'MS:Files','Check BLF, DBC and mapping.');
assert(~isfile(csvFile),'MS:Exists','Use a fresh CSV path.');
validateattributes(channel,{'numeric'},{'positive','scalar','integer','finite'});
db = canDatabase(dbcFile);
definitions = cell(numel(selection),1);
assert(numel(unique(string({selection.Message})))==numel(selection),'MS:Duplicate','Select each message once.');
for k = 1:numel(selection)
    definitions{k} = messageInfo(db,char(selection(k).Message));
end
info = vertcat(definitions{:});
extendedMask = logical([info.Extended]);
std = [info(~extendedMask).ID];
ext = [info(extendedMask).ID];
args = {};
if ~isempty(std), args = [args {'CANStandardFilter',double(std)}]; end
if ~isempty(ext), args = [args {'CANExtendedFilter',double(ext)}]; end
bus = blfread(blfFile,channel,'Database',db,args{:});
assert(~isempty(bus),'MS:Channel','No matching frames in channel %d.',channel);
timestamp = seconds(bus.Time);
assert(all(isfinite(timestamp)) && all(diff(timestamp)>=0),'MS:Clock','Inspect BLF timestamp ordering.');
frames = table(timestamp,repmat(channel,height(bus),1),double(bus.ID),double(bus.Extended), ...
    double(bus.Length),'VariableNames',{'Time_s','Channel','CAN_ID','Extended','Length'});
use = false(height(bus),1);
stats = cell(numel(selection),8);
for k = 1:numel(selection)
    msg = info(k);
    ids = bus.ID==msg.ID & bus.Extended==msg.Extended;
    ok = ids & ~bus.Error & ~bus.Remote & bus.Length==msg.Length;
    assert(any(ok) && all(strcmp(bus.Name(ok),msg.Name)) && ~any(ok & use), ...
        'MS:Frame','Missing or ambiguous DBC match for %s.',msg.Name);
    use = use | ok;
    signals = canSignalTimetable(bus(ok,:),char(msg.Name));
    if isstruct(signals), signals = signals.(char(msg.Name)); end
    assert(isequal(signals.Time,bus.Time(ok)),'MS:Rows','Unexpected decoded time order.');
    fields = cellstr(string(selection(k).Signals));
    aliases = fields;
    if isfield(selection,'Columns') && ~isempty(selection(k).Columns)
        aliases = cellstr(string(selection(k).Columns));
    end
    assert(~isempty(fields) && numel(fields)==numel(aliases),'MS:Aliases','Check signal/column pairs.');
    for j = 1:numel(fields)
        name = aliases{j};
        assert(isvarname(name) && ~ismember(name,frames.Properties.VariableNames), ...
            'MS:Alias','Column %s is invalid or repeated. Supply unique Columns.',name);
        values = signals.(fields{j});
        assert((isnumeric(values) || islogical(values)) && isreal(values) && iscolumn(values), ...
            'MS:Field','Expected a scalar numeric field for %s.',fields{j});
        frames.(name) = nan(height(bus),1);
        frames.(name)(ok) = double(values);
    end
    times = timestamp(ok);
    gaps = diff(times);
    if isempty(gaps), gaps = NaN; end
    stats(k,:) = {string(msg.Name),double(msg.ID),nnz(ok),nnz(ids & ~ok), ...
        times(1),times(end),median(gaps),max(gaps)};
end
frames = frames(use,:);
report = cell2table(stats,'VariableNames',{'Message','ID','Frames','Rejected', ...
    'First_s','Last_s','MedianGap_s','MaxGap_s'});
writetable(frames,csvFile);
disp(report)
end
