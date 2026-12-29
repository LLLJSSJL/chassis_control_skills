function [copyFile, names] = ms_wire_copy(sourceFile, copyFile, inputs, outputs, stopTime)
% Wire a new SLX only. Paths are relative to the model, with escaped slashes.
% inputs: Block, Port, Variable, Step and optional Position [l t r b].
% outputs: Block, Port, Name. Use [] for already wired inputs.
[ok,original] = fileattrib(char(sourceFile));
assert(ok && isfile(original.Name) && ~isfile(copyFile),'MS:Paths','Need a source and a fresh copy path.');
[~,src,srcExt] = fileparts(original.Name);
[~,model,ext] = fileparts(copyFile);
assert(strcmpi(srcExt,'.slx') && strcmpi(ext,'.slx') && isvarname(model) && ...
    ~strcmpi(src,model) && ~bdIsLoaded(model) && isempty(which(model)), ...
    'MS:CopyName','Use a new SLX model name that is not on the path.');
names = cellstr(string({outputs.Name}));
assert(~isempty(names) && all(cellfun(@isvarname,names)) && numel(unique(names))==numel(names), ...
    'MS:LogNames','Use distinct output identifiers.');
copyfile(original.Name,copyFile);
[ok,copy] = fileattrib(char(copyFile));
assert(ok && copy.UserWrite,'MS:Copy','Copy must be writable.');
copyFile = copy.Name;
load_system(copyFile);
owned = onCleanup(@() close_system(model,0));
assert(strcmpi(get_param(model,'FileName'),copyFile),'MS:WrongModel','Wrong copy loaded.');
destinations = zeros(numel(inputs),1);
for k = 1:numel(inputs)
    spec = inputs(k);
    validateattributes(spec.Step,{'numeric'},{'scalar','finite','positive'});
    assert(isvarname(spec.Variable),'MS:Variable','Invalid workspace variable.');
    target = [model '/' char(spec.Block)];
    parent = get_param(target,'Parent');
    ports = get_param(target,'PortHandles');
    dst = ports.Inport(spec.Port);
    assert(~ismember(dst,destinations),'MS:Duplicate','Repeated destination.');
    destinations(k) = dst;
    xy = get_param(dst,'Position');
    pos = [xy(1)-210 xy(2)-13 xy(1)-70 xy(2)+13];
    if isfield(spec,'Position') && ~isempty(spec.Position), pos = spec.Position; end
    block = add_block('simulink/Sources/From Workspace',[parent '/Replay_' spec.Variable], ...
        'MakeNameUnique','on','Position',pos,'VariableName',spec.Variable, ...
        'SampleTime',sprintf('%.17g',spec.Step),'Interpolate','off', ...
        'OutputAfterFinalValue','Holding final value','ZeroCross','off');
    line = get_param(dst,'Line');
    if line ~= -1
        old = get_param(line,'SrcPortHandle');
        assert(old~=-1,'MS:Dangling','Resolve dangling line at %s.',target);
        siblings = get_param(get_param(old,'Line'),'DstPortHandle');
        siblings = siblings(siblings~=dst & siblings~=-1);
        delete_line(parent,old,dst);
        for other = siblings(:)'
            assert(get_param(get_param(other,'Line'),'SrcPortHandle')==old, ...
                'MS:Branch','An unrelated branch changed at %s.',target);
        end
    end
    srcPorts = get_param(block,'PortHandles');
    add_line(parent,srcPorts.Outport(1),dst,'autorouting','on');
    assert(get_param(get_param(dst,'Line'),'SrcPortHandle')==srcPorts.Outport(1),'MS:Connect','Wiring failed.');
    fprintf('%s -> %s/%d at %.9g s\n',spec.Variable,target,spec.Port,spec.Step);
end
logged = zeros(numel(outputs),1);
for k = 1:numel(outputs)
    spec = outputs(k);
    target = [model '/' char(spec.Block)];
    ports = get_param(target,'PortHandles');
    port = ports.Outport(spec.Port);
    assert(~ismember(port,logged),'MS:Duplicate','Repeated output port.');
    logged(k) = port;
    if get_param(port,'Line')==-1
        parent = get_param(target,'Parent');
        xy = get_param(port,'Position');
        term = add_block('simulink/Sinks/Terminator',[parent '/ReplaySink'], ...
            'MakeNameUnique','on','Position',[xy(1)+80 xy(2)-10 xy(1)+100 xy(2)+10]);
        sink = get_param(term,'PortHandles');
        add_line(parent,port,sink.Inport(1),'autorouting','on');
    end
    set_param(port,'DataLogging','on','DataLoggingNameMode','Custom', ...
        'DataLoggingName',names{k},'DataLoggingDecimateData','off','DataLoggingLimitDataPoints','off');
    fprintf('%s/%d -> %s\n',target,spec.Port,names{k});
end
set_param(model,'SignalLogging','on','SignalLoggingName','logsout');
if nargin>=5
    validateattributes(stopTime,{'numeric'},{'scalar','positive','finite'});
    set_param(model,'StartTime','0','StopTime',sprintf('%.17g',stopTime));
end
save_system(model);
end
