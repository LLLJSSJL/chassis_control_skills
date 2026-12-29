function [waveforms, stats] = ms_run_cases(modelFile, cases, signalNames, outDir, expectedRelease)
% cases(k) has Name, Variables (struct), StopTime (seconds). Scalar real logsout signals.
% Call with the intended project initialized. Set up signal logging in the model/copy.
assert(strcmp(version('-release'), expectedRelease), 'MS:Release', 'Wrong MATLAB release.');
[found, info] = fileattrib(char(modelFile));
assert(found && isfile(info.Name), 'MS:Model', 'Model file missing.');
modelFile = info.Name;
[~,model] = fileparts(modelFile);
signalNames = cellstr(string(signalNames));
assert(~isempty(cases) && ~isempty(signalNames) && numel(unique(signalNames))==numel(signalNames));
assert(numel(unique(string({cases.Name})))==numel(cases), 'MS:CaseNames', 'Duplicate names.');
assert(~isfile(outDir) && ~isfolder(outDir),'MS:Outputs','Use a fresh output subdirectory.');
openedHere = ~bdIsLoaded(model);
if openedHere
    load_system(modelFile);
end
leaveModel = onCleanup(@() closeOwned(model, openedHere));
assert(strcmpi(get_param(model,'FileName'),modelFile), 'MS:NameCollision', 'A different model with the same name is loaded.');
assert(strcmp(get_param(model,'SimulationStatus'),'stopped') && strcmp(get_param(model,'Dirty'),'off'), ...
    'MS:ModelBusy', 'Finish the open simulation and use a saved model or a separate copy.');
[ok,msg] = mkdir(outDir);
assert(ok,'MS:Outputs','Cannot create result folder: %s',msg);
resultSlices = cell(numel(cases),numel(signalNames));
statRows = cell(numel(resultSlices),8);
try
    for k = 1:numel(cases)
        c = cases(k);
        validateattributes(c.StopTime,{'numeric'},{'scalar','positive','finite'});
        in = Simulink.SimulationInput(model);
        keys = fieldnames(c.Variables);
        for j = 1:numel(keys)
            name = keys{j};
            in = in.setVariable(name,c.Variables.(name));
        end
        if isfield(c,'RootInputs') && ~isempty(c.RootInputs)
            blocks = find_system(model,'SearchDepth',1,'BlockType','Inport');
            assert(numel(blocks)==numel(c.RootInputs),'MS:RootPorts','Map all regular root Inports.');
            dataset = Simulink.SimulationData.Dataset;
            for j = 1:numel(c.RootInputs)
                spec = c.RootInputs(j);
                block = [model '/' char(spec.Block)];
                assert(any(strcmp(blocks,block)) && str2double(get_param(block,'Port'))==j, ...
                    'MS:RootOrder','Expected root Inport %d at %s.',j,block);
                dataset = dataset.addElement(c.Variables.(spec.Variable),char(spec.Block));
                in = in.setBlockParameter(block,'Interpolate','off');
            end
            in = in.setExternalInput(dataset);
        end
        in = in.setModelParameter('StopTime',sprintf('%.17g',c.StopTime), ...
            'SimulationMode','normal','SignalLogging','on','SignalLoggingName','logsout', ...
            'ReturnWorkspaceOutputs','on');
        fprintf('Running %s | %s | %.6g s\n',model,c.Name,c.StopTime);
        result = sim(in);
        ds = result.get('logsout');
        names = ds.getElementNames();
        for j = 1:numel(signalNames)
            signal = signalNames{j};
            match = find(strcmp(names,signal));
            assert(isscalar(match),'MS:LoggedSignal','Missing or duplicate log name "%s".',signal);
            element = ds.getElement(match);
            series = element.Values;
            assert(isa(series,'timeseries') && (isnumeric(series.Data) || islogical(series.Data)) && isreal(series.Data), ...
                'MS:SignalType','Select a real scalar numeric or logical timeseries signal.');
            t = double(series.Time(:));
            y = double(series.Data(:));
            assert(numel(t)==numel(y) && ~isempty(t) && all(isfinite(t)) && all(isfinite(y)) && all(diff(t)>=0), ...
                'MS:SignalData','Invalid time or samples for %s.',signal);
            dt = diff(t);
            dt = dt(dt>0);
            n = numel(t);
            resultSlices{k,j} = table(repmat(string(c.Name),n,1),repmat(string(signal),n,1),t,y, ...
                'VariableNames',{'Case','Signal','Time_s','Value'});
            statRows((j-1)*numel(cases)+k,:) = {string(c.Name),string(signal),n,t(1),t(end),median(dt),min(y),max(y)};
        end
    end
    waveforms = vertcat(resultSlices{:});
    stats = cell2table(statRows,'VariableNames',{'Case','Signal','Samples','First_s','Last_s','MedianDt_s','Min','Max'});
    release = version('-release'); %#ok<NASGU>
    save(fullfile(outDir,'results.mat'),'waveforms','stats','cases','modelFile','release');
    writetable(waveforms,fullfile(outDir,'waveforms.csv'));
    writetable(stats,fullfile(outDir,'stats.csv'));
catch ex
    fid = fopen(fullfile(outDir,'simulation_error.txt'),'wt','n','UTF-8');
    if fid >= 0
        fprintf(fid,'%s\n',getReport(ex,'extended','hyperlinks','off'));
        fclose(fid);
    end
    rethrow(ex)
end
end

function closeOwned(model, openedHere)
if openedHere && bdIsLoaded(model) && strcmp(get_param(model,'Dirty'),'off')
    close_system(model,0);
end
end
